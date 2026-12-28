# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from base64 import b64decode

from odoo import Command
from odoo.tests import tagged
from odoo.tools.binary import BinaryBytes

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

# 1x1 PNG
PNG = BinaryBytes(
    b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNg+M/AAAADAQEAGN2N2wAAAABJRU5ErkJggg==")
)


@tagged("post_install", "-at_install")
class TestAccountProductImage(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_a.image_1920 = PNG
        cls.invoice = cls._create_move("out_invoice")

    @classmethod
    def _create_move(cls, move_type):
        return cls.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": cls.partner_a.id,
                "invoice_date": "2026-12-01",
                "invoice_line_ids": [
                    Command.create({"display_type": "line_section", "name": "Section"}),
                    Command.create({"product_id": cls.product_a.id, "price_unit": 100}),
                    Command.create({"product_id": cls.product_b.id, "price_unit": 50}),
                    Command.create({"name": "Without product", "price_unit": 10}),
                ],
            }
        )

    def _count_images(self, move):
        html, _type = self.env["ir.actions.report"]._render_qweb_html("account.account_invoices", move.ids)
        return html.decode().count('alt="Image"')

    def test_line_image(self):
        for move_type in ("out_invoice", "out_refund", "in_invoice"):
            with self.subTest(move_type=move_type):
                lines = self._create_move(move_type).invoice_line_ids
                self.assertEqual(lines.filtered("x_product_image").product_id, self.product_a)

    def test_form(self):
        self.assertIn('name="x_product_image"', self.env["account.move"].get_view(view_type="form")["arch"])

    def test_report(self):
        self.invoice.action_post()
        self.assertEqual(self._count_images(self.invoice), 1, "Only the product with an image")
        self.invoice.company_id.x_hide_invoice_image_pdf = True
        self.assertEqual(self._count_images(self.invoice), 0)

    def test_setting(self):
        """The option of the settings is written on the company."""
        self.env["res.config.settings"].create({"x_hide_invoice_image_pdf": True}).execute()
        self.assertTrue(self.env.company.x_hide_invoice_image_pdf)
