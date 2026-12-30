# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots of the consultant sheet (RO, static/description/), of readme/USAGE.md (EN,
# static/description/en/) and the demo GIF. Same data as deltatech_mrp_bom_vendor_cost, plus the
# Costs tab of the bill of materials.
#
#   ./odoo/odoo-bin -c odoo.conf -d <db> --without-demo=True \
#       -i deltatech_mrp_bom_vendor_cost_overhead,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_mrp_bom_vendor_cost_overhead:TestVendorCostOverheadScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

from odoo.addons.deltatech_mrp_bom_vendor_cost.tests.screenshot_seed import open_wizard, seed_desk, then_click

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

VIEWPORT = (1400, 1000)
# below 1200 px, Odoo 20 moves the Vendor Cost button under "More"; the height shows the overhead lines
GIF_VIEWPORT = (1200, 960)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestVendorCostOverheadScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_mrp_bom_vendor_cost_overhead"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        seed_desk(cls)
        cls.bom.write(
            {
                "overhead_amount": 500.0,
                "duration": 0.25,
                "utility_consumption": 12.0,
                "net_salary_rate": 35.0,
                "salary_contributions": 8.0,
            }
        )
        cls.env.flush_all()

    def _bom_url(self):
        return f"action={self.act_bom}&menu_id={self.menu_bom}&model=mrp.bom&view_type=form&id={self.bom.id}"

    def _shots(self):
        wizard = open_wizard(self.bom, 50)
        return [
            {
                "url": self._bom_url(),
                "name": "01_fila_costuri.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                # the tab added by deltatech_mrp_cost is the last one and has no name
                "eval": "[...document.querySelectorAll('.o_notebook_headers button.nav-link')].pop().click()",
                "highlight": [
                    "div[name='overhead_amount']",
                    "div[name='utility_consumption']",
                    "div[name='net_salary_rate']",
                    "div[name='salary_contributions']",
                    "div[name='duration']",
                ],
            },
            {
                "url": self._bom_url(),
                "name": "02_cost_cu_regie.png",
                "wait": ".o_form_view",
                "eval": wizard,
                "highlight": [".modal div[name='include_overhead']", ".modal div[name='total_cost']"],
            },
            {
                "url": self._bom_url(),
                "name": "03_cost_fara_regie.png",
                "wait": ".o_form_view",
                "eval": then_click(wizard, ".modal div[name='include_overhead'] input"),
                "highlight": [".modal div[name='include_overhead']", ".modal div[name='total_cost']"],
            },
            {
                "url": self._bom_url(),
                "name": "04_comparare_cu_regie.png",
                "wait": ".o_form_view",
                "eval": then_click(wizard, ".modal button.nav-link[name='quantities']"),
                "highlight": [".modal td[name='unit_cost']"],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=VIEWPORT, hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=VIEWPORT, hide_systray=True, lang="en_US")

    def test_capture_gif(self):
        self.capture_gif(
            [
                {"goto": self._bom_url(), "wait": ".o_form_view", "timeout": 60000},
                {
                    "caption": "Overhead and hourly rates are on the bill of materials",
                    "click": ".o_notebook_headers li:last-child button.nav-link",
                    "hold": 2500,
                },
                {
                    "caption": "The vendor cost of a batch now includes them",
                    "click": "button[name='action_vendor_cost']",
                    "wait_after": ".modal .o_data_row",
                    "hold": 1500,
                },
                {"type": "50", "into": ".modal div[name='quantity'] input", "clear": True},
                {"press": "Tab", "hold": 2500},
                {
                    "caption": "Turn the option off to see materials and operations only",
                    "click": ".modal div[name='include_overhead'] input",
                    "hold": 2500,
                },
                {
                    "caption": "And on again for the full batch cost",
                    "click": ".modal div[name='include_overhead'] input",
                    "hold": 2500,
                },
                {"caption": "", "hide_cursor": True, "hold": 600},
            ],
            lang="en_US",
            viewport=GIF_VIEWPORT,
        )
