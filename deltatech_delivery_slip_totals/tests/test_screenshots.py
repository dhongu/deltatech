# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Totaluri și semnături pe aviz": RO pentru fișă, EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN). Compania
# „Demo Mobilă SRL". Seed: o livrare cu trei unități de măsură (unități, duzine, kg), cu
# greutăți pe produse și două colete.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_delivery_slip_totals,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_delivery_slip_totals:TestDeliverySlipTotalsScreenshots --stop-after-init
import json
import unittest
from urllib.parse import quote

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

REPORT = "stock.report_deliveryslip"
OPTIONS = ["x_hide_slip_quantity", "x_hide_slip_weight", "x_hide_slip_packages", "x_hide_slip_signatures"]

SCROLL_TO_OPTIONS = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 40 && !document.querySelector("div[name='x_hide_slip_quantity']"); i++) {
        await sleep(250);
    }
    await sleep(1000);
    document.querySelector("div[name='x_hide_slip_quantity']").scrollIntoView({block: 'center'});
    await sleep(500);
}"""

# pe raport conturul se desenează direct pe blocuri: stratul de evidențiere al mixinului iese
# decalat pe pagina de raport
OUTLINE_BLOCKS = """() => {
    for (const name of ['delivery_slip_totals', 'delivery_slip_signatures']) {
        const el = document.querySelector(`div[name='${name}']`);
        el.style.outline = '3px solid #f0820e';
        el.style.outlineOffset = '4px';
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestDeliverySlipTotalsScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_delivery_slip_totals"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Mobilă SRL")
        assert company.currency_id.name == "RON"
        env = cls.env(context=dict(cls.env.context, lang="ro_RO"))
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("stock.group_stock_manager", "uom.group_uom", "stock.group_tracking_lot"):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
        # antet fără sigla implicită „Your Logo” și fără subsolul în română al mixinului (apare și pe EN)
        company.write(
            {
                "logo": False,
                "report_footer": False,
                "external_report_layout_id": env.ref("web.external_layout_standard").id,
            }
        )

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        admin.name = "Ion Gestionaru"
        stock = warehouse.lot_stock_id
        customers = env.ref("stock.stock_location_customers")
        unit = env.ref("uom.product_uom_unit")
        dozen = env.ref("uom.product_uom_dozen")
        kg = env.ref("uom.product_uom_kgm")
        desk, handle, sand = env["product.product"].create(
            [
                {"name": "Masă de birou 140 cm", "default_code": "MB-140", "weight": 22, "uom_id": unit.id},
                {"name": "Mâner din aluminiu", "default_code": "MA-12", "weight": 0.25, "uom_id": unit.id},
                {"name": "Nisip cuarțos", "default_code": "NQ-01", "weight": 1, "uom_id": kg.id},
            ]
        )
        (desk | handle | sand).write({"is_storable": True})
        for product in (desk, handle, sand):
            env["stock.quant"]._update_available_quantity(product, stock, 200)
        cls.customer = env["res.partner"].create(
            {
                "name": "Magazin Exemplu SRL",
                "street": "Str. Lungă nr. 5",
                "city": "Brașov",
                "country_id": env.ref("base.ro").id,
            }
        )
        cls.picking = env["stock.picking"].create(
            {
                "picking_type_id": warehouse.out_type_id.id,
                "location_id": stock.id,
                "location_dest_id": customers.id,
                "partner_id": cls.customer.id,
                "user_id": admin.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_qty": qty,
                            "product_uom": uom.id,
                            "location_id": stock.id,
                            "location_dest_id": customers.id,
                        }
                    )
                    for product, qty, uom in ((desk, 4, unit), (handle, 2, dozen), (sand, 12.5, kg))
                ],
            }
        )
        cls.picking.action_confirm()
        cls.picking.action_assign()
        box1, box2 = env["stock.package"].create([{"name": "COLET-001"}, {"name": "COLET-002"}])
        lines = cls.picking.move_line_ids
        lines.filtered(lambda line: line.product_id == desk).result_package_id = box1
        lines.filtered(lambda line: line.product_id != desk).result_package_id = box2
        env.flush_all()

        cls.act_settings = env.ref("stock.action_stock_config_settings").id
        cls.act_out = env.ref("stock.action_picking_tree_outgoing").id
        cls.menu_stock = env.ref("stock.menu_stock_root").id

    # ------------------------------------------------------------------
    def _picking_url(self):
        return (
            f"action={self.act_out}&menu_id={self.menu_stock}&model=stock.picking&view_type=form&id={self.picking.id}"
        )

    def _set_partner_lang(self, lang):
        """Avizul se tipărește în limba clientului."""
        self.customer.lang = lang
        self.env.flush_all()

    def _shots_before(self):
        return [
            {
                "url": f"action={self.act_settings}&model=res.config.settings&view_type=form",
                "name": "01_setari_aviz.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": SCROLL_TO_OPTIONS,
                "highlight": [f".o_setting_box:has(div[name='{name}'])" for name in OPTIONS],
                "trim": False,
            },
            {
                "url": self._picking_url(),
                "name": "02_livrare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='move_ids'] th[data-name='product_uom']", "button[name='button_validate']"],
            },
            {
                "url": self._picking_url(),
                "name": "03_colete.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_detailed_operations']",
                "wait_after": ".o_list_view",
                "settle": 2000,
                "eval": "() => new Promise((r) => setTimeout(r, 2000))",
                "highlight": {
                    "ro_RO": "th:has-text('Pachet destinație')",
                    "en_US": "th:has-text('Destination Package')",
                },
            },
        ]

    def _shot_report(self):
        return self.report_shot(
            REPORT,
            self.picking,
            "04_aviz_totaluri.png",
            eval=OUTLINE_BLOCKS,
        )

    def _capture(self, lang):
        self._set_partner_lang(lang)
        self.capture_screenshots(self._shots_before(), hide_systray=True, lang=lang)
        self.picking.move_ids.picked = True
        self.picking.button_validate()
        assert self.picking.state == "done"
        self.env.flush_all()
        self.capture_screenshots([self._shot_report()], viewport=(1100, 950), lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        context = {"lang": "en_US", "allowed_company_ids": self.env.company.ids}
        report = f"/report/html/{REPORT}/{self.picking.id}?context={quote(json.dumps(context))}"
        scroll = (
            "() => document.querySelector(\"div[name='%s']\").scrollIntoView({block: 'center', behavior: 'smooth'})"
        )
        return [
            {"goto": self._picking_url(), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "A delivery with units, dozens and kilograms", "hold": 2000},
            {"caption": "Validate it as usual", "click": "button[name='button_validate']", "hold": 1500},
            {"caption": "Open the delivery slip", "path": report, "wait": "div[name='delivery_slip_totals']"},
            {"eval": scroll % "delivery_slip_totals", "hold": 500},
            {"caption": "Totals per unit, weight and packages", "move": "div[name='total_packages']", "hold": 2500},
            {"eval": scroll % "delivery_slip_signatures", "hold": 500},
            {"caption": "Names, dates and signatures at the end", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self._set_partner_lang("en_US")
        self.capture_gif(self._gif_steps(), lang="en_US")
