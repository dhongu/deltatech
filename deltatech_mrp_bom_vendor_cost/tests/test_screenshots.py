# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots of the consultant sheet (RO, static/description/), of readme/USAGE.md (EN,
# static/description/en/) and the demo GIF, on the demo company "Demo Mobilă SRL" in RON.
#
# Run on a database without deltatech_mrp_cost, so the overhead bridge is not installed:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_mrp_bom_vendor_cost,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_mrp_bom_vendor_cost:TestVendorCostScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

from .screenshot_seed import open_wizard, seed_desk, then_click

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

VIEWPORT = (1400, 1000)
# below 1200 px, Odoo 20 moves the Vendor Cost button under "More"
GIF_VIEWPORT = (1200, 750)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestVendorCostScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_mrp_bom_vendor_cost"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        seed_desk(cls)

    def _bom_url(self):
        return f"action={self.act_bom}&menu_id={self.menu_bom}&model=mrp.bom&view_type=form&id={self.bom.id}"

    def _shots(self):
        wizard = open_wizard(self.bom, 50)
        return [
            {
                "url": f"model=product.template&view_type=form&id={self.leg.product_tmpl_id.id}",
                "name": "01_preturi_furnizor.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "click_btn": "button.nav-link[name='purchase']",
                "wait_after": "div[name='seller_ids'] .o_data_row",
                "highlight": ["div[name='seller_ids']"],
            },
            {
                "url": self._bom_url(),
                "name": "02_lista_de_materiale.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_vendor_cost']"],
            },
            {
                "url": self._bom_url(),
                "name": "03_cost_lot.png",
                "wait": ".o_form_view",
                "eval": wizard,
                "highlight": [
                    ".modal div[name='quantity']",
                    ".modal .alert-warning",
                    ".modal .alert-info",
                    ".modal div[name='total_cost']",
                ],
            },
            {
                "url": self._bom_url(),
                "name": "04_comparare_cantitati.png",
                "wait": ".o_form_view",
                "eval": then_click(wizard, ".modal button.nav-link[name='quantities']"),
                "highlight": [".modal th[data-name='unit_cost']", ".modal th[data-name='price_changes']"],
            },
            {
                "url": self._bom_url(),
                "name": "05_confirmare_pret_cost.png",
                "wait": ".o_form_view",
                "eval": then_click(wizard, ".modal button[name='action_set_standard_price']"),
                "highlight": [".modal-footer .btn-primary:not([name='action_set_standard_price'])"],
            },
        ]

    def _shot_product(self):
        return {
            "url": f"model=product.template&view_type=form&id={self.desk.product_tmpl_id.id}",
            "name": "06_pret_cost_produs.png",
            "wait": ".o_form_view",
            "highlight": ["div[name='standard_price']"],
        }

    def _capture(self, **kwargs):
        self.desk.standard_price = 190.0
        self.capture_screenshots(self._shots(), viewport=VIEWPORT, hide_systray=True, **kwargs)
        wizard = self.admin_env["mrp.bom.vendor.cost"].create({"bom_id": self.bom.id, "quantity": 50})
        wizard.action_set_standard_price()
        self.env.flush_all()
        self.capture_screenshots([self._shot_product()], viewport=VIEWPORT, hide_systray=True, **kwargs)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def test_capture_gif(self):
        self.capture_gif(
            [
                {"goto": self._bom_url(), "wait": ".o_form_view", "timeout": 60000},
                {"caption": "A desk with four components and one operation", "hold": 1500},
                {
                    "caption": "What does a batch cost at vendor prices?",
                    "click": "button[name='action_vendor_cost']",
                    "wait_after": ".modal .o_data_row",
                    "hold": 2000,
                },
                {
                    "caption": "Change the batch quantity",
                    "type": "200",
                    "into": ".modal div[name='quantity'] input",
                    "clear": True,
                },
                {"press": "Tab", "hold": 1500},
                {"caption": "Each component gets the price break for the batch", "hold": 2500},
                {
                    "caption": "Compare several quantities side by side",
                    "click": ".modal button.nav-link[name='quantities']",
                    "wait_after": ".modal div[name='quantity_ids'] .o_data_row",
                    "hold": 3000,
                },
                {"caption": "", "hide_cursor": True, "hold": 600},
            ],
            lang="en_US",
            viewport=GIF_VIEWPORT,
        )
