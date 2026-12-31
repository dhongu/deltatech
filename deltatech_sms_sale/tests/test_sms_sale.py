from unittest.mock import patch

from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user

from odoo.addons.sms.tools.sms_api import SmsApi


class TestSaleOrderSmsNotifications(TransactionCase):
    def setUp(self):
        super().setUp()
        # niciun SMS real: gateway-ul IAP e înlocuit cu un mock care răspunde „trimis"
        self.sent_sms = []

        def _fake_send_sms_batch(api, messages, delivery_reports_url=False):
            results = []
            for message in messages:
                for number in message["numbers"]:
                    self.sent_sms.append({"number": number["number"], "body": message["content"]})
                    results.append({"uuid": number["uuid"], "state": "success"})
            return results

        patcher = patch.object(SmsApi, "_send_sms_batch", _fake_send_sms_batch)
        patcher.start()
        self.addCleanup(patcher.stop)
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

    def test_sms_notifications_on_confirm(self):
        """Test SMS notifications when a sale order is confirmed"""
        sale_order = self.sale_order

        # Ensure company settings are enabled
        self.company.write(
            {
                "sale_order_sms_confirm": True,
                "sale_order_sms_confirm_template_id": self.env.ref(
                    "deltatech_sms_sale.sms_template_data_sale_order_confirm"
                ).id,
            }
        )

        # Call action_confirm which should trigger SMS notification
        try:
            sale_order.action_confirm()
        except AccessError:
            # If current user doesn't have access rights, ignore this test
            self.skipTest("Current user does not have access rights to send SMS")

        self.assertEqual(len(self.sent_sms), 1, "One confirmation SMS should be sent")
        self.assertIn(sale_order.name, self.sent_sms[0]["body"])
        self.assertIn("confirmed", self.sent_sms[0]["body"])

    def test_sms_notifications_on_post(self):
        """Test SMS notifications when a sale order is posted"""
        sale_order = self.sale_order

        # Ensure company settings are enabled
        self.company.write(
            {
                "sale_order_sms_post": True,
                "sale_order_sms_post_template_id": self.env.ref(
                    "deltatech_sms_sale.sms_template_data_sale_order_post"
                ).id,
            }
        )

        # Call _send_order_confirmation_mail which should trigger SMS notification
        try:
            sale_order._send_order_confirmation_mail()
        except AccessError:
            # If current user doesn't have access rights, ignore this test
            self.skipTest("Current user does not have access rights to send SMS")

        self.assertEqual(len(self.sent_sms), 1, "One post SMS should be sent")
        self.assertIn(sale_order.name, self.sent_sms[0]["body"])
        self.assertIn("posted", self.sent_sms[0]["body"])

    def test_no_sms_when_disabled(self):
        """No SMS when the option is off or the customer has no phone"""
        self.company.write({"sale_order_sms_confirm": False})
        self.sale_order.action_confirm()
        self.assertFalse(self.sent_sms)

        self.company.write({"sale_order_sms_confirm": True})
        self.partner.phone = False
        order = self.sale_order.copy()
        order.action_confirm()
        self.assertFalse(self.sent_sms)

    def test_sale_manager_sms_template_access(self):
        """Sales Administrator: reads all SMS templates, manages only the sale order ones"""
        manager = new_test_user(self.env, login="sms_sale_manager", groups="sales_team.group_sale_manager")
        self.assertFalse(manager.has_group("base.group_system"))
        sale_model = self.env["ir.model"]._get("sale.order")
        partner_model = self.env["ir.model"]._get("res.partner")
        Template = self.env["sms.template"].with_user(manager)

        other = self.env["sms.template"].create({"name": "Partner SMS", "model_id": partner_model.id, "body": "Hi"})
        self.assertEqual(other.with_user(manager).name, "Partner SMS")

        template = Template.create({"name": "Order SMS", "model_id": sale_model.id, "body": "Hi"})
        template.write({"body": "Hello"})
        template.unlink()

        company_model = self.env["ir.model"]._get("res.company")
        with self.assertRaises(AccessError):
            Template.create({"name": "Company SMS", "model_id": company_model.id, "body": "Hi"})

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

    def test_sms_online_confirmation_sends_one_sms(self):
        self._enable_sms()
        self.sale_order.with_context(send_email=True).action_confirm()
        self.assertEqual(len(self.sent_sms), 1)
        self.assertIn("confirmed", self.sent_sms[0]["body"])

    def test_sms_online_confirmation_without_confirm_sms_sends_post(self):
        self._enable_sms()
        self.company.sale_order_sms_confirm = False
        self.sale_order.with_context(send_email=True).action_confirm()
        self.assertEqual(len(self.sent_sms), 1)
        self.assertIn("posted", self.sent_sms[0]["body"])

    def test_settings_tab_shown_without_sale_management(self):
        arch = self.env["res.config.settings"].get_view(view_type="form")["arch"]
        app = etree.fromstring(arch).find(".//app[@name='sale_management']")
        self.assertEqual(app.get("notApp"), "0")
