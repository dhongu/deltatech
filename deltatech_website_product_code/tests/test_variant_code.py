# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from urllib.parse import parse_qs, urlparse

from odoo.tests import tagged
from odoo.tests.common import HttpCase


@tagged("post_install", "-at_install")
class TestProductCodeVariants(HttpCase):
    """#3493: /shop/product-code/<code> resolves the codes of the variants."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "WPC Color",
                "create_variant": "always",
                "value_ids": [(0, 0, {"name": "Red"}), (0, 0, {"name": "Blue"})],
            }
        )
        red, blue = cls.attribute.value_ids
        cls.template = cls.env["product.template"].create(
            {
                "name": "WPC Multi Variant",
                "type": "consu",
                "is_published": True,
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": cls.attribute.id, "value_ids": [(6, 0, [red.id, blue.id])]})
                ],
            }
        )
        cls.variants = {}
        for variant in cls.template.product_variant_ids:
            color = variant.product_template_attribute_value_ids.product_attribute_value_id
            code = "WPCRED01" if color == red else "WPCBLUE01"
            variant.default_code = code
            cls.variants[code] = (variant, color)
        cls.unpublished = cls.env["product.template"].create(
            {
                "name": "WPC Hidden Variant",
                "type": "consu",
                "is_published": False,
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": cls.attribute.id, "value_ids": [(6, 0, [red.id, blue.id])]})
                ],
            }
        )
        cls.unpublished.product_variant_ids[0].default_code = "WPCHIDDEN01"

    def test_variant_code_redirects_with_that_variant_selected(self):
        self.assertFalse(self.template.default_code)
        slug = self.env["ir.http"]._slug
        for code, (_variant, color) in self.variants.items():
            response = self.url_open(f"/shop/product-code/{code}", allow_redirects=False)
            self.assertEqual(response.status_code, 301, code)
            location = urlparse(response.headers["Location"])
            self.assertEqual(location.path, self.template.website_url, code)
            self.assertEqual(parse_qs(location.query).get(slug(self.attribute)), [slug(color)], code)

    def test_variant_code_opens_the_page_of_that_variant(self):
        for code, (variant, _color) in self.variants.items():
            response = self.url_open(f"/shop/product-code/{code}")
            self.assertEqual(response.status_code, 200, code)
            self.assertIn(f'data-product-id="{variant.id}"', response.text, code)

    def test_unpublished_variant_code_is_not_found(self):
        response = self.url_open("/shop/product-code/WPCHIDDEN01", allow_redirects=False)
        self.assertEqual(response.status_code, 404)
