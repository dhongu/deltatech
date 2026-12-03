# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Motive de retur la comenzile de vânzare" — generate în timpul
# testelor, pe compania „Demo Retail SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează patru comenzi de vânzare confirmate: trei cu motiv de retur, dintre care una facturată
# și stornată printr-o notă de credit (valoarea returului e recalculată ca de acțiunea programată),
# și una fără motiv, pe care se alege motivul în pasul 2 și în GIF.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sale_return_cause,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_return_cause:TestSaleReturnCauseScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command, fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Deschide tab-ul „Alte informații” și așteaptă să se așeze, ca evidențierile să rămână pe câmpuri.
OPEN_OTHER_INFO = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("a.nav-link[name='other_information']").click();
    for (let i = 0; i < 40 && !document.querySelector("div[name='return_amount']"); i++) {
        await sleep(250);
    }
    await sleep(1500);
}"""

# Deschide lista de motive a câmpului „Motiv retur" din formularul comenzii.
OPEN_CAUSE_DROPDOWN = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("a.nav-link[name='other_information']").click();
    for (let i = 0; i < 40 && !document.querySelector("div[name='return_cause_id'] input"); i++) {
        await sleep(250);
    }
    await sleep(1000);
    const input = document.querySelector("div[name='return_cause_id'] input");
    input.focus();
    input.click();
    for (let i = 0; i < 40 && !document.querySelector('.o-autocomplete--dropdown-menu'); i++) {
        await sleep(250);
    }
    await sleep(800);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleReturnCauseScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_return_cause"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Retail SRL")
        env = cls.env
        # într-o bază instalată doar cu româna, engleza e inactivă și capturile EN ar ieși în română
        env["res.lang"]._activate_lang("en_US")
        # planul RO aduce TVA 21% și conturile 707/4427/4111; o bază fără țară RO are planul generic
        if company.chart_template != "ro":
            env["account.chart.template"].try_loading("ro", company, install_demo=False)
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [Command.link(env.ref("sales_team.group_sale_manager").id)]
        env = env(context=dict(env.context, allowed_company_ids=[company.id]))
        cls.env = env

        def product(name, code, price):
            return env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "list_price": price}
            )

        # lista de prețuri implicită rămâne în moneda de la instalare (USD): comenzile folosesc una în RON
        pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": company.currency_id.id}
        )

        def partner(name, city):
            return env["res.partner"].create(
                {
                    "name": name,
                    "is_company": True,
                    "city": city,
                    "lang": "ro_RO",
                    "property_product_pricelist": pricelist.id,
                }
            )

        chair = product("Scaun ergonomic de birou", "SC-ERG", 650.0)
        desk = product("Birou reglabil electric", "BR-EL", 1890.0)
        lamp = product("Lampă LED de birou", "LP-LED", 145.0)

        def cause(xmlid):
            return env.ref(f"deltatech_sale_return_cause.{xmlid}")

        def order(customer, lines, return_cause=None):
            so = env["sale.order"].create(
                {
                    "partner_id": customer.id,
                    "user_id": admin.id,
                    "order_line": [
                        Command.create({"product_id": prod.id, "product_uom_qty": qty}) for prod, qty in lines
                    ],
                }
            )
            so.action_confirm()
            if return_cause:
                so.return_cause_id = cause(return_cause)
            return so

        # comanda pe care se alege motivul (pasul 2 și GIF-ul)
        cls.order_new = order(partner("Birotica Plus SRL", "Iași"), [(chair, 4), (lamp, 4)])
        # comanda facturată și stornată: valoarea returului vine din nota de credit
        cls.order_refund = order(partner("Office Concept SRL", "Cluj-Napoca"), [(desk, 2)], "cause_does_not_fit")
        order(partner("Casa Modernă SRL", "Brașov"), [(chair, 2)], "cause_not_satisfied")
        order(partner("Atelier Design SRL", "Timișoara"), [(lamp, 6)], "cause_wrong_shipped")

        invoice = cls.order_refund._create_invoices()
        invoice.action_post()
        reversal = (
            env["account.move.reversal"]
            .with_context(active_model="account.move", active_ids=invoice.ids)
            .create({"date": fields.Date.today(), "reason": "Retur marfă", "journal_id": invoice.journal_id.id})
        )
        credit_note = env["account.move"].browse(reversal.refund_moves()["res_id"])
        # returul acoperă un singur birou din două
        credit_note.invoice_line_ids.quantity = 1
        credit_note.action_post()
        # ce face acțiunea programată zilnică „Check and Update Return Amount"
        cls.order_refund.check_and_update_return_amount()

        # Analiza vânzărilor se deschide grupată pe motivul de retur (pivot), pe comenzile confirmate
        env["ir.filters"].create(
            {
                "name": "Motive de retur",
                "model_id": "sale.report",
                "user_ids": [Command.set(admin.ids)],
                "is_default": True,
                "domain": "[('return_cause_id', '!=', False)]",
                "context": "{'pivot_row_groupby': ['return_cause_id'], 'pivot_measures': ['price_total', '__count']}",
            }
        )
        env.flush_all()

    def _order_url(self, order):
        action = self.env.ref("sale.action_orders")
        menu = self.env.ref("sale.menu_sale_order")
        return f"action={action.id}&menu_id={menu.id}&model=sale.order&view_type=form&id={order.id}"

    def _shots(self):
        causes_action = self.env.ref("deltatech_sale_return_cause.action_sale_return_cause")
        causes_menu = self.env.ref("deltatech_sale_return_cause.menu_sale_return_cause")
        orders_action = self.env.ref("sale.action_orders")
        orders_menu = self.env.ref("sale.menu_sale_order")
        report_action = self.env.ref("sale.action_order_report_all")
        report_menu = self.env.ref("sale.menu_reporting_sales")
        return [
            {
                "url": f"action={causes_action.id}&menu_id={causes_menu.id}&model=sale.return.cause&view_type=list",
                "name": "01_lista_motive_retur.png",
                "wait": ".o_list_view",
                "timeout": 60000,
                "highlight": ["th[data-name='name']", "th[data-name='active']"],
            },
            {
                "url": self._order_url(self.order_new),
                "name": "02_comanda_alegere_motiv.png",
                "wait": ".o_form_view",
                "eval": OPEN_CAUSE_DROPDOWN,
                "highlight": ["div[name='return_cause_id']"],
            },
            {
                "url": self._order_url(self.order_refund),
                "name": "03_comanda_valoare_retur.png",
                "wait": ".o_form_view",
                "eval": OPEN_OTHER_INFO,
                "highlight": [
                    "div[name='return_cause_id']",
                    "div[name='return_amount']",
                    "button[name='action_view_invoice']",
                ],
            },
            {
                "url": f"action={orders_action.id}&menu_id={orders_menu.id}&model=sale.order&view_type=list",
                "name": "04_lista_comenzi_motiv.png",
                "wait": ".o_list_view",
                "highlight": ["th[data-name='return_cause_id']"],
            },
            {
                "url": f"action={report_action.id}&menu_id={report_menu.id}&model=sale.report&view_type=pivot",
                "name": "05_analiza_vanzari_motive.png",
                "wait": ".o_pivot",
                "settle": 2500,
                "highlight": [".o_pivot table tbody tr:not(:first-child) th"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        report_action = self.env.ref("sale.action_order_report_all")
        report_menu = self.env.ref("sale.menu_reporting_sales")
        return [
            {"goto": self._order_url(self.order_new), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "The customer sends this order back", "move": "div[name='order_line']", "hold": 1800},
            {"caption": "Its return cause goes in the Other Info tab", "click": "a.nav-link[name='other_information']"},
            {"caption": "The salesperson picks the return cause", "click": "div[name='return_cause_id'] input"},
            {"type": "Does not", "into": "return_cause_id", "wait_after": ".o-autocomplete--dropdown-menu"},
            {"wait": ".o-autocomplete--dropdown-item", "click": ".o-autocomplete--dropdown-item:first-child"},
            {"click": ".o_form_button_save", "hold": 1200},
            {"goto": self._order_url(self.order_refund), "wait": ".o_form_view"},
            {"click": "a.nav-link[name='other_information']", "hold": 600},
            {
                "caption": "Once refunded, the credit note sets the amount",
                "move": "div[name='return_amount']",
                "hold": 2500,
            },
            {
                "goto": f"action={report_action.id}&menu_id={report_menu.id}&model=sale.report&view_type=pivot",
                "wait": ".o_pivot",
            },
            {"caption": "Sales Analysis groups orders by cause", "move": ".o_pivot table", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
