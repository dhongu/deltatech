# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Recepție din factura furnizorului" — generate în timpul
# testelor, pe compania „Demo Comerț SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează un furnizor, două produse stocabile, trei facturi de achiziție (una netrimisă
# încă la confirmare, una cu comanda generată și confirmată, una postată cu recepția
# validată), o comandă de achiziție cu o linie negativă (transferul de retur) și o a doua
# companie, activă la confirmarea facturii, ca să se vadă că ordinul ia compania facturii.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_invoice_receipt,deltatech_doc_screenshots \
#       --test-tags=/deltatech_invoice_receipt:TestInvoiceReceiptScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command, fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Afișează coloana opțională Disc.% (ascunsă implicit) în tabelul liniilor și o colorează.
SHOW_DISCOUNT = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const toggle = document.querySelector('.o_field_x2many .o_optional_columns_dropdown_toggle');
    if (!toggle) {
        return;
    }
    toggle.closest('button, .dropdown-toggle, .o-dropdown').click();
    await sleep(600);
    const box = document.querySelector(".o-dropdown--menu input[name='discount']");
    if (box && !box.checked) {
        box.click();
        await sleep(600);
    }
    document.querySelector('.o_form_sheet, .o_form_view').click();
    await sleep(600);
    const style = document.createElement('style');
    style.textContent = "th[data-name='discount'], td[name='discount'] {background: #fde7cf !important;}";
    document.head.appendChild(style);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestInvoiceReceiptScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_invoice_receipt"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Comerț SRL")
        env = cls.env
        cls.company = company
        if company.chart_template != "ro":
            env["account.chart.template"].try_loading("ro", company, install_demo=False)
        cls.other_company = env["res.company"].create(
            {"name": "Demo Servicii SRL", "currency_id": company.currency_id.id}
        )
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(cls.other_company.id)], "company_id": company.id})
        groups = ["purchase.group_purchase_manager", "stock.group_stock_manager", "base.group_multi_company"]
        admin.group_ids = [Command.link(env.ref(x).id) for x in groups]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        acc_371 = env["account.account"].search([("code", "in", ("371", "371000"))], limit=1)
        warehouse.lot_stock_id.valuation_account_id = acc_371
        categ = env["product.category"].create(
            {"name": "Marfă", "property_cost_method": "average", "property_valuation": "real_time"}
        )

        def product(name, code, price):
            return env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    "categ_id": categ.id,
                    "standard_price": price,
                }
            )

        cls.paper = product("Hârtie copiator A4", "HC-A4", 22.0)
        cls.toner = product("Toner imprimantă", "TN-100", 180.0)
        cls.vendor = env["res.partner"].create(
            {"name": "Papetărie Distribuție SRL", "is_company": True, "city": "Cluj-Napoca", "lang": "ro_RO"}
        )
        today = fields.Date.context_today(env["res.partner"])

        def bill(ref, lines, bill_env=env):
            return bill_env["account.move"].create(
                {
                    "move_type": "in_invoice",
                    "partner_id": cls.vendor.id,
                    "invoice_date": today,
                    "ref": ref,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "product_id": prod.id,
                                "quantity": qty,
                                "price_unit": price,
                                "discount": disc,
                            }
                        )
                        for prod, qty, price, disc in lines
                    ],
                }
            )

        # 1. factura așteptând confirmarea (pasul 1)
        cls.bill_new = bill("FF-2026-0101", [(cls.paper, 20, 25.0, 0.0), (cls.toner, 2, 200.0, 10.0)])
        # 2. prima confirmare: comanda e generată ca cerere de ofertă (pașii 2-3)
        cls.bill_rfq = bill("FF-2026-0105", [(cls.paper, 18, 24.0, 0.0), (cls.toner, 2, 200.0, 10.0)])
        cls.bill_rfq.action_post()
        cls.order_rfq = cls.bill_rfq.invoice_line_ids.purchase_line_id.order_id
        # 3. comanda confirmată, factura încă ciornă (pasul 4)
        cls.bill_order = bill("FF-2026-0102", [(cls.paper, 10, 25.0, 0.0), (cls.toner, 1, 200.0, 10.0)])
        cls.bill_order.action_post()
        cls.order = cls.bill_order.invoice_line_ids.purchase_line_id.order_id
        cls.order.button_confirm()
        # 3. factura postată, cu recepția validată (pașii 5-7)
        cls.bill_done = bill("FF-2026-0103", [(cls.paper, 5, 25.0, 0.0)])
        cls.bill_done.action_post()
        cls.order_done = cls.bill_done.invoice_line_ids.purchase_line_id.order_id
        cls.order_done.button_confirm()
        cls.bill_done.action_post()
        cls.receipt_done = cls.order_done.picking_ids[:1]
        cls.stock_entry = cls.receipt_done.move_ids.account_move_id[:1]
        # 4. factura confirmată cu o altă companie activă (pasul 8)
        cls.bill_company = bill("FF-2026-0104", [(cls.toner, 1, 200.0, 0.0)])
        cls.bill_company.with_company(cls.other_company).action_post()
        cls.order_company = cls.bill_company.invoice_line_ids.purchase_line_id.order_id
        # 5. linie negativă (pasul 9)
        cls.order_return = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "order_line": [Command.create({"product_id": cls.paper.id, "product_qty": -3, "price_unit": 25.0})],
            }
        )
        cls.order_return.button_confirm()
        env.flush_all()

    def _url(self, action_xmlid, menu_xmlid, model, res_id=None, view_type="form"):
        action = self.env.ref(action_xmlid)
        menu = self.env.ref(menu_xmlid)
        url = f"action={action.id}&menu_id={menu.id}&model={model}&view_type={view_type}"
        return f"{url}&id={res_id}" if res_id else url

    def _bill_url(self, move):
        return self._url(
            "account.action_move_in_invoice_type", "account.menu_finance_payables", "account.move", move.id
        )

    def _po_url(self, order):
        return self._url("purchase.purchase_form_action", "purchase.menu_purchase_root", "purchase.order", order.id)

    def _picking_url(self, picking):
        return self._url("stock.action_picking_tree_all", "stock.menu_stock_root", "stock.picking", picking.id)

    def _shots(self):
        shots = [
            {
                "url": self._bill_url(self.bill_new),
                "name": "01_factura_furnizor.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_post']", "div[name='invoice_date']"],
            },
            {
                "url": self._bill_url(self.bill_rfq),
                "name": "02_factura_dupa_confirmare.png",
                "wait": ".o_form_view",
                "full": True,
                "eval": SHOW_DISCOUNT,
                "highlight": [
                    {
                        "ro_RO": "button.oe_stat_button:has-text('Achiziții')",
                        "en_US": "button.oe_stat_button:has-text('Purchase')",
                    }
                ],
            },
            {
                "url": self._po_url(self.order_rfq),
                "name": "03_comanda_generata.png",
                "wait": ".o_form_view",
                "full": True,
                "eval": SHOW_DISCOUNT,
                "highlight": ["button[name='button_confirm']", "div[name='partner_ref']"],
            },
            {
                "url": self._po_url(self.order),
                "name": "04_comanda_confirmata.png",
                "wait": ".o_form_view",
                "full": True,
            },
            {
                "url": self._bill_url(self.bill_done),
                "name": "05_factura_postata.png",
                "wait": ".o_form_view",
                "full": True,
            },
            {
                "url": self._picking_url(self.receipt_done),
                "name": "06_receptie_validata.png",
                "wait": ".o_form_view",
                "full": True,
            },
            self.account_move_shot(self.bill_done, "07_nota_factura.png"),
        ]
        if self.stock_entry:
            shots.append(self.account_move_shot(self.stock_entry, "08_nota_stoc.png"))
        shots += [
            {
                "url": self._po_url(self.order_company),
                "name": "09_comanda_compania_facturii.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Alte informații", "en_US": "Other Information"},
                "highlight": ["div[name='company_id']"],
            },
            {
                "url": self._po_url(self.order_return),
                "name": "10_comanda_linie_negativa.png",
                "wait": ".o_form_view",
                "full": True,
            },
            {
                "url": self._picking_url(self.order_return.picking_ids.filtered(lambda p: p.state != "cancel")[-1]),
                "name": "11_transfer_retur.png",
                "wait": ".o_form_view",
                "full": True,
            },
        ]
        return shots

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        po_button = "div.o_form_statusbar button[name='button_confirm']"
        return [
            {"goto": self._bill_url(self.bill_new), "wait": ".o_form_view"},
            {"caption": "A vendor bill with stock products, on no order", "hold": 2200},
            {"caption": "Confirm: the purchase order is generated"},
            {"click": "button[name='action_post']", "hold": 2500},
            {"caption": "The order appears on the bill, as a quotation"},
            {"click": "div.o-form-buttonbox button:has-text('Purchase')", "wait_after": ".o_form_view", "hold": 1800},
            {"caption": "Confirm the order, then the bill again"},
            {"click": po_button, "hold": 2500},
            {"goto": self._bill_url(self.bill_new), "wait": ".o_form_view"},
            {"click": "button[name='action_post']", "hold": 2500},
            {"caption": "The bill is posted, the receipt is validated"},
            {"hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
