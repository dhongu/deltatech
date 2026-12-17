# © 2024 Deltatech
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase


class TestWebsiteFloatingWidget(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Widget = cls.env["website.floating.widget"]

    def test_01_widget_defaults(self):
        """Test default values of a new widget"""
        widget = self.Widget.create(
            {
                "name": "Test Widget",
                "link": "https://example.com",
            }
        )
        self.assertEqual(widget.icon, "fa-info")
        self.assertEqual(widget.type, "url")
        self.assertEqual(widget.button_shape, "circle")
        self.assertTrue(widget.active)
        self.assertTrue(widget.display_on_desktop)
        self.assertTrue(widget.display_on_mobile)
        self.assertEqual(widget.background_color, "#875A7B")
        self.assertEqual(widget.text_color, "#FFFFFF")

    def test_02_get_link(self):
        """Test the get_link method for different types"""
        # URL type
        widget_url = self.Widget.create({"name": "URL Widget", "link": "https://example.com", "type": "url"})
        self.assertEqual(widget_url.get_link(), "https://example.com")

        # Phone type
        widget_phone = self.Widget.create({"name": "Phone Widget", "link": "123456789", "type": "phone"})
        self.assertEqual(widget_phone.get_link(), "tel:123456789")

        # Email type
        widget_email = self.Widget.create({"name": "Email Widget", "link": "test@example.com", "type": "email"})
        self.assertEqual(widget_email.get_link(), "mailto:test@example.com")

    def test_03_icon_preview(self):
        """Test the computed icon_preview field"""
        widget = self.Widget.create(
            {
                "name": "Preview Widget",
                "icon": "fa-phone",
                "link": "123456789",
            }
        )
        self.assertIn("fa-phone", widget.icon_preview)
        self.assertIn('style="font-size: 24px;"', widget.icon_preview)

        widget.icon = "fa-envelope"
        self.assertIn("fa-envelope", widget.icon_preview)


@tagged("post_install", "-at_install")
class TestWebsiteFloatingWidgetAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.widget = cls.env["website.floating.widget"].create({"name": "W", "link": "https://example.com"})
        cls.internal = new_test_user(cls.env, login="fw_internal", groups="base.group_user")
        cls.designer = new_test_user(
            cls.env, login="fw_designer", groups="base.group_user,website.group_website_designer"
        )

    def test_internal_user_read_only(self):
        widget = self.widget.with_user(self.internal)
        self.assertEqual(widget.name, "W")
        with self.assertRaises(AccessError):
            widget.write({"link": "https://evil.example"})
        with self.assertRaises(AccessError):
            widget.unlink()
        with self.assertRaises(AccessError):
            self.env["website.floating.widget"].with_user(self.internal).create({"name": "X"})

    def test_designer_can_manage(self):
        Widget = self.env["website.floating.widget"].with_user(self.designer)
        new = Widget.create({"name": "D", "link": "https://example.com"})
        new.write({"link": "https://example.org"})
        new.unlink()
