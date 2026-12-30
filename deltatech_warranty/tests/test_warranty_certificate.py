# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tools import html2plaintext

REPORT = "deltatech_warranty.action_report_warranty_certificate"


@tagged("post_install", "-at_install")
class TestWarrantyCertificate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Certificate Customer"})
        cls.laptop, cls.phone, cls.cable = cls.env["product.product"].create(
            [
                {"name": "Certificate Laptop", "type": "consu", "warranty_months": 24},
                {"name": "Certificate Phone", "type": "consu", "warranty_months": 12},
                {"name": "Certificate Cable", "type": "consu"},
            ]
        )
        cls.seller = cls.env.company.partner_id
        cls.seller.vat = False
        # the registration number comes with the Romanian localization
        if "nrc" in cls.seller._fields:
            cls.seller.nrc = "J99/123/2020"
        cls.report = cls.env.ref(REPORT)

    def _invoice(self, products, move_type="out_invoice", post=True, extra=()):
        invoice = self.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": self.partner.id,
                "invoice_date": "2026-01-15",
                "invoice_line_ids": [
                    *[(0, 0, {"product_id": p.id, "quantity": 3, "price_unit": 10, "tax_ids": []}) for p in products],
                    *[(0, 0, vals) for vals in extra],
                ],
            }
        )
        if post:
            invoice.action_post()
        return invoice

    def _text(self, invoices):
        return html2plaintext(self.env["ir.actions.report"]._render_qweb_html(REPORT, invoices.ids)[0])

    def _is_offered(self, invoice):
        return self.report.id in self.report.get_valid_action_reports("account.move", invoice.ids)

    def test_certificate(self):
        extra = [
            {"display_type": "line_section", "name": "Certificate Section"},
            {"name": "Certificate Transport", "quantity": 1, "price_unit": 5, "tax_ids": []},
        ]
        invoice = self._invoice(self.laptop | self.phone | self.cable, extra=extra)
        self.assertTrue(self._is_offered(invoice))
        text = self._text(invoice)
        for expected in (
            invoice.name,
            self.env.company.name,
            "Certificate Customer",
            "Certificate Laptop",
            "24",
            "Certificate Phone",
            "12",
        ):
            self.assertIn(expected, text)
        if "nrc" in self.seller._fields:
            self.assertIn("J99/123/2020", text)
        for unexpected in ("Certificate Cable", "Certificate Section", "Certificate Transport"):
            self.assertNotIn(unexpected, text)

    def test_no_product_with_warranty(self):
        invoice = self._invoice(self.cable)
        self.assertFalse(self._is_offered(invoice))
        with self.assertRaises(UserError):
            self._text(invoice)

    def test_other_documents(self):
        for move_type, post in (("out_invoice", False), ("out_refund", True), ("in_invoice", True)):
            with self.subTest(move_type=move_type, post=post):
                move = self._invoice(self.laptop, move_type, post)
                self.assertFalse(self._is_offered(move))
                with self.assertRaises(UserError):
                    self._text(move)

    def test_sale_receipt(self):
        self.assertIn("Certificate Laptop", self._text(self._invoice(self.laptop, "out_receipt")))

    def test_several_invoices(self):
        """Only the invoices that need a certificate are printed."""
        first, second = self._invoice(self.laptop), self._invoice(self.phone)
        without = self._invoice(self.cable)
        text = self._text(first | without | second)
        self.assertIn(first.name, text)
        self.assertIn(second.name, text)
        self.assertNotIn(without.name, text)

    def test_customer_language(self):
        self.env["res.lang"]._activate_lang("ro_RO")
        self.env["ir.module.module"].search([("name", "=", "deltatech_warranty")])._update_translations("ro_RO")
        self.partner.lang = "ro_RO"
        text = self._text(self._invoice(self.laptop))
        self.assertIn("Certificat de garanție", text)
        self.assertIn("Certificate Laptop", text)
