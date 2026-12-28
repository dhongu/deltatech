# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from base64 import b64decode

from odoo import Command
from odoo.tests import TransactionCase, tagged
from odoo.tools.binary import BinaryBytes

# 1x1 PNG
PNG = BinaryBytes(
    b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNg+M/AAAADAQEAGN2N2wAAAABJRU5ErkJggg==")
)


@tagged("post_install", "-at_install")
class TestPurchaseProductImage(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        products = cls.env["product.product"].create(
            [{"name": "With image", "image_1920": PNG}, {"name": "Without image"}]
        )
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": cls.env["res.partner"].create({"name": "Vendor"}).id,
                "order_line": [
                    Command.create({"display_type": "line_section", "name": "Section", "product_qty": 0}),
                    *[Command.create({"product_id": product.id, "product_qty": 1}) for product in products],
                ],
            }
        )

    def _count_images(self, report):
        html, _type = self.env["ir.actions.report"]._render_qweb_html(report, self.order.ids)
        return html.decode().count('alt="Image"')

    def test_line_image(self):
        section, with_image, without_image = self.order.order_line
        self.assertEqual(with_image.x_product_image, with_image.product_id.image_128)
        self.assertTrue(with_image.x_product_image)
        self.assertFalse(without_image.x_product_image)
        self.assertFalse(section.x_product_image)

    def test_form(self):
        arch = self.env["purchase.order"].get_view(view_type="form")["arch"]
        self.assertIn('name="x_product_image"', arch)

    def test_reports(self):
        for report in ("purchase.report_purchase_quotation", "purchase.action_report_purchase_order"):
            with self.subTest(report=report):
                self.order.company_id.x_hide_purchase_image_pdf = False
                self.assertEqual(self._count_images(report), 1, "Only the product with an image")
                self.order.company_id.x_hide_purchase_image_pdf = True
                self.assertEqual(self._count_images(report), 0)

    def test_setting(self):
        """The option of the settings is written on the company."""
        self.env["res.config.settings"].create({"x_hide_purchase_image_pdf": True}).execute()
        self.assertTrue(self.env.company.x_hide_purchase_image_pdf)
        self.assertTrue(self.env["res.config.settings"].create({}).x_hide_purchase_image_pdf)
