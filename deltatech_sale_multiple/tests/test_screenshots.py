# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Cantitate minimă și multiplu de vânzare" — generate în
# timpul testelor, în limba RO (fișă) și EN (readme/USAGE.md), pe „RO Company" în RON.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sale_multiple,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

QTY_GROUP = "div[name='qty_multiple']"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleMultipleScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_multiple"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        cls.partner = env["res.partner"].create({"name": "Ferma Verde SRL"})
        # oferte în RON, fără taxe, ca să nu apară USD sau o cotă de TVA străină de subiect
        ron = env.ref("base.RON")
        ron.active = True
        cls.pricelist = env["product.pricelist"].create({"name": "Listă RON", "currency_id": ron.id})
        # produs creat cu regulile completate chiar la creare (cazul corectat în #3950)
        cls.product = env["product.template"].create(
            {
                "name": "Cutie șuruburi M8",
                "list_price": 40.0,
                "is_storable": True,
                "taxes_id": [(5,)],
                "qty_multiple": 5.0,
                "qty_minim": 10.0,
            }
        )
        # preț fix în RON, ca să nu apară o conversiune cu zecimale
        env["product.pricelist.item"].create(
            {
                "pricelist_id": cls.pricelist.id,
                "applied_on": "1_product",
                "product_tmpl_id": cls.product.id,
                "compute_price": "fixed",
                "fixed_price": 40.0,
            }
        )
        cls.order = env["sale.order"].create({"partner_id": cls.partner.id, "pricelist_id": cls.pricelist.id})
        line = env["sale.order.line"]
        # 7 buc. cerute -> 10 (minim); 12 buc. cerute -> 15 (multiplu de 5)
        line.create(
            {
                "order_id": cls.order.id,
                "product_id": cls.product.product_variant_id.id,
                "product_uom_qty": 7.0,
            }
        )
        line.create(
            {
                "order_id": cls.order.id,
                "product_id": cls.product.product_variant_id.id,
                "product_uom_qty": 12.0,
            }
        )
        # ofertă goală, pentru GIF-ul demo
        cls.gif_order = env["sale.order"].create({"partner_id": cls.partner.id, "pricelist_id": cls.pricelist.id})
        env.flush_all()
        cls.quotation_action = env.ref("sale.action_quotations_with_onboarding")
        cls.sales_menu = env.ref("sale.sale_menu_root")
        cls.product_action = env.ref("sale.product_template_action")

    def _shots(self):
        return [
            {
                "url": f"action={self.product_action.id}&id={self.product.id}&model=product.template&view_type=form",
                "name": "01_produs_cantitati.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Vânzări", "en_US": "Sales"},
                "highlight": [QTY_GROUP, "div[name='qty_minim']"],
                "settle": 2000,
            },
            {
                "url": f"action={self.quotation_action.id}&id={self.order.id}&model=sale.order&view_type=form",
                "name": "02_comanda_cantitati_corectate.png",
                "wait": ".o_form_view",
                "settle": 2500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        menu = self.env.ref("sale.sale_menu_root")
        url = (
            f"action={self.quotation_action.id}&id={self.gif_order.id}"
            f"&menu_id={menu.id}&model=sale.order&view_type=form"
        )
        return [
            {"goto": url},
            {
                "caption": {
                    "ro_RO": "Un produs se vinde doar în cutii de 5",
                    "en_US": "A product that sells only in boxes of 5",
                }
            },
            {"click": ".o_field_x2many_list_row_add a"},
            {"click": "div[name='product_template_id'] input"},
            {"type": "Cutie"},
            {"wait": ".o-autocomplete--dropdown-menu", "click": ".o-autocomplete--dropdown-item:first-child"},
            {
                "caption": {
                    "ro_RO": "Operatorul cere doar 7 bucăți",
                    "en_US": "The operator asks for just 7 pieces",
                }
            },
            {"type": "7", "into": "product_uom_qty", "clear": True},
            {"press": "Tab", "hold": 800},
            {
                "caption": {
                    "ro_RO": "Cantitatea urcă singură la minimul de 10",
                    "en_US": "The quantity rises to the minimum of 10",
                },
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # pagina Apps este în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
