from unittest.mock import patch

from lxml import etree

from odoo.tests import TransactionCase

from odoo.addons.sms.models.sms_sms import SmsSms


class SimulatedFailure(Exception):
    """Failure raised after the confirmation, to force a rollback."""


class TestSaleOrderSmsNotifications(TransactionCase):
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")  # Assuming main_company is your company record

        # Create a partner with a phone number for testing
        self.partner = self.env["res.partner"].create(
            {
                "name": "Test Partner",
                "phone": "+1234567890",  # Replace with a valid phone number
            }
        )

        # Create a product for testing (demo data is not available in test db)
        self.product = self.env["product.product"].create(
            {
                "name": "Test Product",
                "type": "consu",
                "list_price": 100,
            }
        )

        # Create a sale order for testing
        self.sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "company_id": self.company.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1,
                            "price_unit": 100,
                        },
                    )
                ],
            }
        )

    def test_sms_templates_exist(self):
        """Test if SMS templates exist"""
        sms_template_confirm = self.env.ref(
            "deltatech_sms_sale.sms_template_data_sale_order_confirm", raise_if_not_found=False
        )
        sms_template_post = self.env.ref(
            "deltatech_sms_sale.sms_template_data_sale_order_post", raise_if_not_found=False
        )

        self.assertTrue(sms_template_confirm, "SMS Template for sale order confirmation does not exist")
        self.assertTrue(sms_template_post, "SMS Template for sale order post does not exist")

    def test_company_sms_settings(self):
        """Test company SMS settings"""
        company = self.company

        # Check default values
        self.assertTrue(company.sale_order_sms_confirm, "Default value for sale_order_sms_confirm should be True")
        self.assertTrue(company.sale_order_sms_post, "Default value for sale_order_sms_post should be True")

        # Modify company settings
        company.write(
            {
                "sale_order_sms_confirm": False,
                "sale_order_sms_post": False,
                "sale_order_sms_confirm_template_id": False,
                "sale_order_sms_post_template_id": False,
            }
        )

        self.assertFalse(company.sale_order_sms_confirm, "Failed to set sale_order_sms_confirm to False")
        self.assertFalse(company.sale_order_sms_post, "Failed to set sale_order_sms_post to False")
        self.assertFalse(
            company.sale_order_sms_confirm_template_id, "Failed to unset sale_order_sms_confirm_template_id"
        )
        self.assertFalse(company.sale_order_sms_post_template_id, "Failed to unset sale_order_sms_post_template_id")

    def _enable_sms(self):
        self.company.write(
            {
                "sale_order_sms_confirm": True,
                "sale_order_sms_confirm_template_id": self.env.ref(
                    "deltatech_sms_sale.sms_template_data_sale_order_confirm"
                ).id,
                "sale_order_sms_post": True,
                "sale_order_sms_post_template_id": self.env.ref(
                    "deltatech_sms_sale.sms_template_data_sale_order_post"
                ).id,
            }
        )

    def _order_sms(self, order):
        return (
            self.env["sms.sms"]
            .sudo()
            .search([("mail_message_id.res_id", "=", order.id), ("mail_message_id.model", "=", "sale.order")])
        )

    def test_sms_notifications_on_confirm(self):
        """The confirmation SMS is queued, not sent, inside the order transaction"""
        self._enable_sms()
        with patch.object(SmsSms, "_send", autospec=True) as send:
            self.sale_order.action_confirm()
        send.assert_not_called()
        sms = self._order_sms(self.sale_order)
        self.assertEqual(len(sms), 1)
        self.assertEqual(sms.state, "outgoing")
        self.assertEqual(sms.partner_id, self.partner)
        self.assertTrue(self.sale_order.sms_confirm_queued)

    def test_sms_notifications_on_post(self):
        """The order-received SMS is queued, not sent"""
        self._enable_sms()
        with patch.object(SmsSms, "_send", autospec=True) as send:
            self.sale_order._send_order_confirmation_mail()
        send.assert_not_called()
        sms = self._order_sms(self.sale_order)
        self.assertEqual(len(sms), 1)
        self.assertEqual(sms.state, "outgoing")
        self.assertTrue(self.sale_order.sms_post_queued)

    def test_sms_rollback_leaves_no_sms(self):
        """A confirmation rolled back after the SMS step leaves nothing to send"""
        self._enable_sms()
        with patch.object(SmsSms, "_send", autospec=True) as send:
            with self.assertRaises(SimulatedFailure), self.env.cr.savepoint():
                self.sale_order.action_confirm()
                raise SimulatedFailure()
        self.env.invalidate_all()
        send.assert_not_called()
        self.assertFalse(self._order_sms(self.sale_order))
        self.assertEqual(self.sale_order.state, "draft")
        self.assertFalse(self.sale_order.sms_confirm_queued)

        # retry: exactly one SMS
        self.sale_order.action_confirm()
        self.assertEqual(len(self._order_sms(self.sale_order)), 1)

    def test_sms_not_duplicated_on_reconfirm(self):
        """Cancel, reset to draft and confirm again does not queue a second SMS"""
        self._enable_sms()
        self.sale_order.action_confirm()
        self.sale_order._action_cancel()
        self.sale_order.action_draft()
        self.sale_order.action_confirm()
        self.assertEqual(len(self._order_sms(self.sale_order)), 1)

    def test_sms_copy_resets_flag(self):
        """A duplicated order gets its own confirmation SMS"""
        self._enable_sms()
        self.sale_order.action_confirm()
        new_order = self.sale_order.copy()
        self.assertFalse(new_order.sms_confirm_queued)
        new_order.action_confirm()
        self.assertEqual(len(self._order_sms(new_order)), 1)

    def test_sms_without_template_not_queued(self):
        """No template configured: nothing is queued (no empty SMS)"""
        self._enable_sms()
        self.company.sale_order_sms_confirm_template_id = False
        self.sale_order.action_confirm()
        self.assertFalse(self._order_sms(self.sale_order))
        self.assertFalse(self.sale_order.sms_confirm_queued)

    def test_sms_disabled(self):
        """SMS disabled in settings: nothing is queued"""
        self._enable_sms()
        self.company.sale_order_sms_confirm = False
        self.sale_order.action_confirm()
        self.assertFalse(self._order_sms(self.sale_order))

    def test_sms_online_confirmation_sends_one_sms(self):
        self._enable_sms()
        self.sale_order.with_context(send_email=True).action_confirm()
        self.assertEqual(len(self._order_sms(self.sale_order)), 1)
        self.assertTrue(self.sale_order.sms_confirm_queued)
        self.assertFalse(self.sale_order.sms_post_queued)

    def test_sms_online_confirmation_without_confirm_sms_sends_post(self):
        self._enable_sms()
        self.company.sale_order_sms_confirm = False
        self.sale_order.with_context(send_email=True).action_confirm()
        self.assertEqual(len(self._order_sms(self.sale_order)), 1)
        self.assertTrue(self.sale_order.sms_post_queued)

    def test_settings_tab_shown_without_sale_management(self):
        arch = self.env["res.config.settings"].get_view(view_type="form")["arch"]
        app = etree.fromstring(arch).find(".//app[@name='sale_management']")
        self.assertEqual(app.get("notApp"), "0")
