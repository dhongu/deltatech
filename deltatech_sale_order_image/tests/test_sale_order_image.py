# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tools.binary import BinaryBytes

# 1x1 PNG
PNG = BinaryBytes(
    bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000d49444154789c6360f8cfc000000301010018dd8db00000000049454e44ae426082"
    )
)


@tagged("post_install", "-at_install")
class TestSaleOrderImage(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create({"name": "Image product", "image_1920": PNG})
        cls.so = cls.env["sale.order"].create(
            {
                "partner_id": cls.env["res.partner"].create({"name": "Customer"}).id,
                "order_line": [
                    (0, 0, {"display_type": "line_section", "name": "Section"}),
                    (0, 0, {"product_id": cls.product.id, "product_uom_qty": 1}),
                ],
            }
        )

    def _render(self):
        action = self.env.ref("sale.action_report_saleorder")
        html, _ = self.env["ir.actions.report"]._render_qweb_html(action, self.so.ids)
        return html.decode()

    def test_default_enabled(self):
        self.assertTrue(self.env.company.include_image_line)

    def test_image_rendered_when_enabled(self):
        self.env.company.include_image_line = True
        html = self._render()
        self.assertIn("data:image/", html)
        self.assertIn('alt="Image"', html)

    def test_image_hidden_when_disabled(self):
        self.env.company.include_image_line = False
        html = self._render()
        self.assertNotIn('alt="Image"', html)

    def test_line_image(self):
        section, line = self.so.order_line
        self.assertTrue(line.product_image)
        self.assertFalse(section.product_image)
        self.assertIn('name="product_image"', self.env["sale.order"].get_view(view_type="form")["arch"])


@tagged("post_install", "-at_install")
class TestSaleOrderImagePortal(HttpCase):
    def test_portal(self):
        """The image of the portal follows the option of the company."""
        product = self.env["product.product"].create({"name": "Image product", "image_1920": PNG})
        order = self.env["sale.order"].create(
            {
                "partner_id": self.env["res.partner"].create({"name": "Customer"}).id,
                "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 1})],
            }
        )
        order.action_quotation_sent()
        for enabled in (True, False):
            with self.subTest(enabled=enabled):
                order.company_id.include_image_line = enabled
                response = self.url_open(order.get_portal_url())
                self.assertIn("Image product", response.text)
                self.assertEqual('alt="Image"' in response.text, enabled)
        # the standard option already shows the image: not twice
        order.company_id.write({"include_image_line": True, "display_product_images_on_so": True})
        response = self.url_open(order.get_portal_url())
        self.assertIn("o_sale_portal_product_image", response.text)
        self.assertNotIn('alt="Image"', response.text)
