# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO, static/description/), pe „RO Company”, în RON.
#
# Kitul din fișă: 1 × componentă de 10 lei + 2 × componentă de 20 lei = 50 lei; costul de pe fișa
# kitului este 7 lei, ca să se vadă că linia nu îl folosește. Cursul din seed: 5,00 lei/EUR.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> --without-demo \
#       -i deltatech_kit_price,sale_management,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_kit_price:TestKitPriceScreenshots --stop-after-init
import unittest
from datetime import timedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Afișează coloanele ascunse implicit, din selectorul de coloane al liniilor de comandă
JS_SHOW_COST_COLUMNS = """
async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const toggle = document.querySelector("div[name='order_line'] .o_optional_columns_dropdown_toggle");
    toggle.click();
    await sleep(600);
    for (const name of ["purchase_price", "margin", "margin_percent"]) {
        const box = document.querySelector(`.o_optional_columns_dropdown input[name='${name}']`);
        if (box && !box.checked) {
            box.click();
            await sleep(400);
        }
    }
    toggle.click();
    await sleep(600);
    %s
}
"""

# Chenar pe celula de preț și un hint în dreapta ei, care explică etichetele „M:” și „M%:”. Poziția se
# recalculează la fiecare cadru: formularul se lățește după ce chatter-ul este ascuns.
JS_MARGIN_HINT = """
    const cell = () => document.querySelector("div[name='order_line'] tbody td:has([name='margin'])");
    const orange = "#f0820e";
    const frame = document.createElement("div");
    frame.style.cssText = `position:absolute;z-index:2147483000;pointer-events:none;border:3px solid ${orange};`
        + "border-radius:6px;box-shadow:0 0 0 4px rgba(240,130,14,.22);";
    const hint = document.createElement("div");
    hint.style.cssText = `position:absolute;z-index:2147483000;pointer-events:none;background:${orange};color:#fff;`
        + "padding:6px 10px;border-radius:6px;font-size:14px;line-height:1.45;white-space:nowrap;";
    for (const [label, text] of [["M:", "marja liniei"], ["M%:", "marja procentuală"]]) {
        const row = document.createElement("div");
        const bold = document.createElement("b");
        bold.textContent = label;
        row.append(bold, ` ${text}`);
        hint.append(row);
    }
    const arrow = document.createElement("div");
    arrow.style.cssText = "position:absolute;left:-9px;top:50%;margin-top:-8px;border:8px solid transparent;"
        + `border-left:0;border-right:9px solid ${orange};`;
    hint.append(arrow);
    document.body.append(frame, hint);
    const place = () => {
        const box = cell().getBoundingClientRect();
        const left = box.left + window.scrollX;
        const top = box.top + window.scrollY;
        Object.assign(frame.style, {
            left: `${left - 5}px`, top: `${top - 5}px`, width: `${box.width + 10}px`, height: `${box.height + 10}px`,
        });
        Object.assign(hint.style, {
            left: `${left + box.width + 20}px`, top: `${top + (box.height - hint.offsetHeight) / 2}px`,
        });
        requestAnimationFrame(place);
    };
    place();
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestKitPriceScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_kit_price"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        env["res.config.settings"].create({"group_uom": True}).execute()
        for xmlid in ("sales_team.group_sale_manager", "mrp.group_mrp_manager", "uom.group_uom"):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
            env.user.group_ids = [Command.link(env.ref(xmlid).id)]
        env.flush_all()

        eur = env.ref("base.EUR")
        eur.active = True
        eur.rate_ids.sudo().unlink()
        env["res.currency.rate"].sudo().create(
            {
                "name": fields.Date.context_today(admin) - timedelta(days=2),
                "rate": 1 / 5.0,
                "currency_id": eur.id,
                "company_id": company.id,
            }
        )
        cls.pricelist_eur = env["product.pricelist"].create(
            {"name": "Listă EUR", "currency_id": eur.id, "company_id": company.id}
        )
        category = env["product.category"].create({"name": "Seturi", "property_cost_method": "average"})
        tap, valve, cls.kit = env["product.product"].create(
            [
                {
                    "name": name,
                    "type": "consu",
                    "is_storable": storable,
                    "categ_id": category.id,
                    "standard_price": cost,
                    "list_price": price,
                    "taxes_id": False,
                }
                for name, storable, cost, price in (
                    ("Baterie lavoar", True, 10.0, 18.0),
                    ("Sifon lavoar", True, 20.0, 32.0),
                    ("Set lavoar", False, 7.0, 80.0),
                )
            ]
        )
        cls.bom = env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.kit.product_tmpl_id.id,
                "type": "phantom",
                "bom_line_ids": [
                    Command.create({"product_id": tap.id, "product_qty": 1}),
                    Command.create({"product_id": valve.id, "product_qty": 2}),
                ],
            }
        )
        cls.customer = env["res.partner"].create(
            {"name": "Instal Confort SRL", "city": "Ploiești", "country_id": env.ref("base.ro").id}
        )
        cls.order = cls._order()
        cls.order_confirmed = cls._order()
        cls.order_confirmed.action_confirm()
        cls.order_dozen = cls._order(product_uom_id=env.ref("uom.product_uom_dozen").id)
        cls.order_eur = cls._order(cls.pricelist_eur)
        env.flush_all()

    @classmethod
    def _order(cls, pricelist=None, **line_values):
        values = {
            "partner_id": cls.customer.id,
            "order_line": [Command.create({"product_id": cls.kit.id, "product_uom_qty": 1, **line_values})],
        }
        if pricelist:
            values["pricelist_id"] = pricelist.id
        return cls.env["sale.order"].create(values)

    def _order_shot(self, order, name, cells, extra_js=""):
        action = self.env.ref("sale.action_orders")
        menu = self.env.ref("sale.sale_menu_root")
        return {
            "url": f"action={action.id}&menu_id={menu.id}&id={order.id}&model=sale.order&view_type=form",
            "name": name,
            "wait": ".o_form_view",
            "eval": JS_SHOW_COST_COLUMNS % extra_js,
            "highlight": [f"div[name='order_line'] tbody {cell}" for cell in cells],
        }

    def _shots(self):
        cost = "td[name='purchase_price']"
        bom_action = self.env.ref("mrp.mrp_bom_form_action")
        bom_menu = self.env.ref("mrp.menu_mrp_root")
        return [
            {
                "url": f"action={bom_action.id}&menu_id={bom_menu.id}&id={self.bom.id}&model=mrp.bom&view_type=form",
                "name": "01_lista_materiale_kit.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='type']", "div[name='bom_line_ids']"],
            },
            self._order_shot(self.order, "02_comanda_cost_kit.png", [cost]),
            self._order_shot(self.order_confirmed, "03_marja_kit.png", [cost], extra_js=JS_MARGIN_HINT),
            self._order_shot(self.order_dozen, "04_kit_duzina.png", ["[name='product_uom_id']", cost]),
            self._order_shot(self.order_eur, "05_kit_eur.png", [cost]),
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.assertAlmostEqual(self.order.order_line.purchase_price, 50.0)
        self.assertAlmostEqual(self.order_confirmed.order_line.purchase_price, 50.0)
        self.assertAlmostEqual(self.order_dozen.order_line.purchase_price, 600.0)
        self.assertAlmostEqual(self.order_eur.order_line.purchase_price, 10.0)
        self.capture_screenshots(self._shots(), hide_systray=True)
