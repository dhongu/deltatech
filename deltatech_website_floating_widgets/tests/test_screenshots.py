# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Butoane flotante pe website" — generate în timpul testelor,
# în limba RO (fișa) și EN (readme/USAGE.md).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_floating_widgets,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_floating_widgets:TestFloatingWidgetsScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestFloatingWidgetsScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_floating_widgets"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.activate_ro_lang()
        cls.activate_lang("en_US")
        website = cls.env["website"].get_current_website()
        lang_ro = cls.env.ref("base.lang_ro")
        lang_en = cls.env.ref("base.lang_en")
        website.write(
            {
                "name": "Magazin Demo",
                "language_ids": [(6, 0, (lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        cls.env["website.floating.widget"].search([]).unlink()
        Widget = cls.env["website.floating.widget"]
        cls.phone = Widget.create(
            {
                "name": "Call",
                "icon": "fa-phone",
                "type": "phone",
                "link": "+40264123456",
                "sequence": 10,
                "background_color": "#1B7F4B",
            }
        )
        Widget.create(
            {
                "name": "WhatsApp",
                "icon": "fa-whatsapp",
                "type": "url",
                "link": "https://wa.me/40722123456",
                "new_tab": True,
                "sequence": 20,
                "background_color": "#25D366",
                "button_shape": "rounded",
            }
        )
        Widget.create(
            {
                "name": "E-mail",
                "icon": "fa-envelope",
                "type": "email",
                "link": "contact@exemplu.ro",
                "sequence": 30,
                "background_color": "#875A7B",
                "button_shape": "square",
                "display_on_mobile": False,
            }
        )
        cls.action = cls.env.ref("deltatech_website_floating_widgets.website_floating_widget_action")
        cls.menu = cls.env.ref("deltatech_website_floating_widgets.menu_website_floating_widget")
        cls.env.flush_all()

    def _shots(self):
        return [
            # 1. lista butoanelor, cu previzualizarea pictogramei
            {
                "url": f"action={self.action.id}&menu_id={self.menu.id}&view_type=list",
                "name": "01_lista_butoane.png",
                "wait": ".o_list_view",
            },
            # 2. formularul unui buton: tip, legătură, forma și culorile
            {
                "url": f"action={self.action.id}&menu_id={self.menu.id}&id={self.phone.id}"
                "&model=website.floating.widget&view_type=form",
                "name": "02_formular_buton.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='type']", "div[name='link']", "div[name='button_shape']"],
            },
            # 3. site-ul public: butoanele plutesc pe marginea dreaptă
            {
                "path": {"ro_RO": "/", "en_US": "/en"},
                "name": "03_butoane_pe_site.png",
                "wait": ".s_floating_widgets",
                "settle": 2500,
                "highlight": [".s_floating_widgets"],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 950), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 950), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": f"action={self.action.id}&menu_id={self.menu.id}&view_type=list"},
            {"caption": "A designer opens Website > Site > Floating Widgets"},
            {"click": ".o_list_button_add", "hold": 600},
            {"caption": "A new button starts with a name"},
            {"type": "Contact", "into": "name"},
            {"caption": "Then the link, a full web address"},
            {"type": "https://exemplu.ro/contact", "into": "link"},
            {"caption": "Once saved, it is ready for the website"},
            {"click": ".o_form_button_save", "hold": 1800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
