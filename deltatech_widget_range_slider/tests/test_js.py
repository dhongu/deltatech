# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import unit_test_error_checker


@tagged("post_install", "-at_install")
class TestRangeSliderJs(HttpCase):
    """The widget has no server logic: it is tested in the browser with Hoot (static/tests)."""

    def _run_hoot(self, preset):
        self.browser_js(
            f"/web/tests?headless&loglevel=2&preset={preset}&timeout=15000&filter=%40deltatech_widget_range_slider",
            "",
            "",
            login="admin",
            timeout=600,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=unit_test_error_checker,
        )

    def test_hoot_desktop(self):
        """CA1-CA11: Hoot unit tests, desktop (form and editable list)."""
        self._run_hoot("desktop")


@tagged("post_install", "-at_install")
class TestRangeSliderJsMobile(TestRangeSliderJs):
    """CA12: the Hoot tests on a phone-sized, touch browser (44 px handles)."""

    browser_size = "375x667"
    touch_enabled = True

    def test_hoot_desktop(self):
        self.skipTest("desktop only")

    def test_hoot_mobile(self):
        """CA3, CA12: Hoot unit tests, mobile."""
        self._run_hoot("mobile")
