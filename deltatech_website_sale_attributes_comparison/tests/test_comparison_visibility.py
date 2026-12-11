# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import HttpCase


@tagged("post_install", "-at_install")
class TestComparisonVisibility(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Attribute = cls.env["product.attribute"]
        Value = cls.env["product.attribute.value"]

        # Variant attribute: Red is hidden, Black and White stay visible.
        cls.color = Attribute.create({"name": "Specs Color", "create_variant": "always"})
        cls.black, cls.white, cls.red = Value.create(
            [
                {"name": "SpecBlack", "attribute_id": cls.color.id},
                {"name": "SpecWhite", "attribute_id": cls.color.id},
                {"name": "SpecRed", "attribute_id": cls.color.id, "visibility": "hidden"},
            ]
        )
        # no_variant attribute with one hidden value: the comparison page falls
        # back on the line's values for it.
        cls.finish = Attribute.create({"name": "Specs Finish", "create_variant": "no_variant"})
        cls.matte, cls.glossy = Value.create(
            [
                {"name": "SpecMatte", "attribute_id": cls.finish.id},
                {"name": "SpecGlossy", "attribute_id": cls.finish.id, "visibility": "hidden"},
            ]
        )
        # Attribute whose only value on the product is hidden: no row at all.
        cls.secret = Attribute.create({"name": "Specs Secret", "create_variant": "no_variant"})
        cls.secret_value = Value.create(
            {"name": "SpecSecretValue", "attribute_id": cls.secret.id, "visibility": "hidden"}
        )

        cls.template = cls.env["product.template"].create(
            {
                "name": "Specs Test Case",
                "is_published": True,
                "website_published": True,
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {"attribute_id": cls.color.id, "value_ids": [(6, 0, (cls.black | cls.white | cls.red).ids)]},
                    ),
                    (0, 0, {"attribute_id": cls.finish.id, "value_ids": [(6, 0, (cls.matte | cls.glossy).ids)]}),
                    (0, 0, {"attribute_id": cls.secret.id, "value_ids": [(6, 0, cls.secret_value.ids)]}),
                ],
            }
        )
        cls.website = cls.env["website"].get_current_website()

    def _variant(self, value):
        return self.template.product_variant_ids.filtered(
            lambda p: value in p.product_template_attribute_value_ids.product_attribute_value_id
        )

    def test_line_helpers(self):
        lines = self.template.attribute_line_ids
        color_line = lines.filtered(lambda line: line.attribute_id == self.color)
        self.assertEqual(color_line._get_website_visible_value_ids(), self.black | self.white)
        self.assertNotIn(self.secret, lines._filter_website_visible().attribute_id)

    def test_specs_table_categories(self):
        categories = (
            self.template.valid_product_template_attribute_line_ids._prepare_categories_for_display_in_specs_table()
        )
        attributes = self.env["product.attribute"].browse()
        for lines in categories.values():
            attributes |= lines.attribute_id
        self.assertIn(self.color, attributes)
        self.assertIn(self.finish, attributes)
        self.assertNotIn(self.secret, attributes, "A line with only hidden values must get no row")

    def test_product_page_specifications(self):
        self.authenticate(None, None)
        response = self.url_open(self.template.website_url)
        self.assertEqual(response.status_code, 200)
        html = response.text
        start = html.find('id="product_full_spec"')
        self.assertNotEqual(start, -1, "The Specifications section should be rendered")
        specs = html[start : html.find("</section>", start)]
        self.assertIn("SpecBlack", specs)
        self.assertIn("SpecMatte", specs)
        for hidden in ("SpecRed", "SpecGlossy", "SpecSecretValue", "Specs Secret"):
            self.assertNotIn(hidden, specs, f"{hidden} must not appear in the Specifications table")

    def test_comparison_categories(self):
        products = self._variant(self.black) | self._variant(self.red)
        categories = products._prepare_categories_for_display()
        shown = {attribute: values for attributes in categories.values() for attribute, values in attributes.items()}
        self.assertNotIn(self.secret, shown)
        self.assertEqual(shown[self.finish][self._variant(self.black)], self.matte)
        self.assertFalse(
            shown[self.color][self._variant(self.red)],
            "The hidden variant value must not be listed",
        )
        self.assertEqual(shown[self.color][self._variant(self.black)].product_attribute_value_id, self.black)

    def test_comparison_page(self):
        self.authenticate(None, None)
        products = self._variant(self.black) | self._variant(self.white)
        response = self.url_open("/shop/compare?products=" + ",".join(str(i) for i in products.ids))
        self.assertEqual(response.status_code, 200)
        html = response.text
        self.assertIn("SpecMatte", html)
        for hidden in ("SpecGlossy", "SpecSecretValue", "Specs Secret"):
            self.assertNotIn(hidden, html, f"{hidden} must not appear on the comparison page")
