# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import unit_test_error_checker


@tagged("post_install", "-at_install")
class TestStepWizardJs(HttpCase):
    """The view is tested in the browser: Hoot unit tests (static/tests) and a tour."""

    def _run_hoot(self, preset):
        self.browser_js(
            f"/web/tests?headless&loglevel=2&preset={preset}&timeout=15000&filter=%40deltatech_widget_wizard",
            "",
            "",
            login="admin",
            timeout=600,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=unit_test_error_checker,
        )

    def test_hoot_desktop(self):
        """CA1-CA9: Hoot unit tests, desktop."""
        self._run_hoot("desktop")

    def test_tour_export_translation(self):
        """CA11: Export Translation goes through the steps and exports the file."""
        self.start_tour("/odoo/action-base.action_wizard_lang_export", "deltatech_widget_wizard_export", login="admin")


@tagged("post_install", "-at_install")
class TestStepWizardJsMobile(TestStepWizardJs):
    """CA10: the same Hoot tests on a phone-sized, touch browser (bottom sheet dialog)."""

    browser_size = "375x667"
    touch_enabled = True

    def test_hoot_desktop(self):
        self.skipTest("desktop only")

    def test_tour_export_translation(self):
        self.skipTest("desktop only")

    def test_hoot_mobile(self):
        """CA10: Hoot unit tests, mobile (bottom sheet dialog)."""
        self._run_hoot("mobile")
