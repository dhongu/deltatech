# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Indicator bază de test / producție” (RO, pentru fișă).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_test_system,deltatech_doc_screenshots \
#       --test-tags=/deltatech_test_system:TestTestSystemScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

SCROLL_TO_SETTING_JS = """() => {
    const el = document.querySelector("#is_productive_system");
    if (el) { el.scrollIntoView({block: "center"}); }
}"""

TICK_NEUTRALIZED_JS = """() => {
    const box = document.querySelector("div[name='database_is_neutralized'] input");
    if (box && !box.checked) { box.click(); }
    const el = document.querySelector("#is_productive_system");
    if (el) { el.scrollIntoView({block: "center"}); }
}"""


TICK_AND_SAVE_JS = """async () => {
    const box = document.querySelector("div[name='database_is_neutralized'] input");
    if (box && !box.checked) { box.click(); }
    await new Promise((r) => setTimeout(r, 600));
    document.querySelector("button.o_form_button_save").click();
    await new Promise((r) => setTimeout(r, 2500));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestTestSystemScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_test_system"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        # baza e de producție: parametrul nu e setat
        cls.env["ir.config_parameter"].sudo().set_param("database.is_neutralized", False)

    def _shots(self):
        settings = self.env.ref("base_setup.action_general_configuration")
        apps = self.env.ref("base.open_module_tree")
        base = f"action={settings.id}&model=res.config.settings&view_type=form"
        highlight = ["div[name='database_is_neutralized']"]
        return [
            {
                "url": base,
                "name": "01_setare_baza_productie.png",
                "wait": ".o_form_view",
                "eval": SCROLL_TO_SETTING_JS,
                "highlight": highlight,
                "settle": 3000,
            },
            {
                "url": base,
                "name": "02_confirmare_neutralizare.png",
                "wait": ".o_form_view",
                "eval": TICK_NEUTRALIZED_JS,
                "highlight": highlight + ["div[name='confirm_neutralization']"],
                "settle": 3000,
            },
            {
                "url": base,
                "name": "03_blocaj_fara_confirmare.png",
                "wait": ".o_form_view",
                "eval": TICK_AND_SAVE_JS,
                "settle": 1500,
            },
            {
                "url": f"action={apps.id}&model=ir.module.module&view_type=kanban",
                "name": "04_aplicatii_productie.png",
                "wait": ".o_kanban_view",
                "settle": 3000,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())
