# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestRequestFeedback(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ir.config_parameter"].sudo().set_param("sale.days_request_feedback", "3")
        cls.company_a = cls.env.company
        cls.company_b = cls.setup_other_company()["company"]
        cls.invoice_date = date.today() + relativedelta(days=-3)
        cls.company_a.sale_feedback = True
        cls.company_b.sale_feedback = False
        cls.default_template = cls.env.ref("deltatech_sale_feedback.mail_template_sale_feedback")
        cls.custom_template = cls.default_template.copy({"name": "Custom feedback", "subject": "Custom subject"})
        cls.company_a.sale_feedback_template_id = cls.custom_template
        cls.partner = cls.env["res.partner"].create({"name": "Feedback customer", "email": "c@example.com"})
        cls.invoice_a = cls._create_invoice(cls, cls.company_a)
        cls.invoice_b = cls._create_invoice(cls, cls.company_b)

    def _create_invoice(self, company):
        return (
            self.env["account.move"]
            .with_company(company)
            .create(
                {
                    "move_type": "out_invoice",
                    "partner_id": self.partner.id,
                    "invoice_date": self.invoice_date,
                    "company_id": company.id,
                    "invoice_line_ids": [Command.create({"name": "Line", "quantity": 1, "price_unit": 10})],
                }
            )
        )

    def test_cron_respects_company_option(self):
        requested = self.env["account.move"]
        original = type(requested).request_feedback

        def fake(records):
            requested.__class__._test_requested = records

        type(requested).request_feedback = fake
        try:
            self.env["account.move"].cron_request_feedback()
            records = type(requested)._test_requested
        finally:
            type(requested).request_feedback = original
        self.assertIn(self.invoice_a, records)
        self.assertNotIn(self.invoice_b, records)

    def test_request_uses_company_template(self):
        self.invoice_a.request_feedback()
        message = self.invoice_a.message_ids[:1]
        self.assertEqual(message.subject, "Custom subject")

    def test_template_expressions_rendered(self):
        values = self.default_template._generate_template(
            [self.invoice_a.id], ("subject", "email_from", "partner_to", "lang")
        )[self.invoice_a.id]
        self.assertNotIn("${", values["subject"])
        self.assertIn(self.company_a.name, values["subject"])
        self.assertEqual(values["partner_ids"], [self.partner.id])
        self.assertNotIn("${", values.get("lang") or "")
