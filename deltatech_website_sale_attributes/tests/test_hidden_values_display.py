# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import HttpCase


@tagged("post_install", "-at_install")
class TestHiddenValuesDisplay(HttpCase):
    """dhongu/deltatech#4534: hidden values out of the Specifications table and of the
    comparison page, without empty rows or empty category headers left behind."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Attribute = cls.env["product.attribute"]
        Value = cls.env["product.attribute.value"]
        cls.category_secret = cls.env["product.attribute.category"].create({"name": "SpecSecretCategory"})

        # Variant attribute: Red is hidden, Black and White stay visible.
        cls.color = Attribute.create({"name": "Specs Color", "create_variant": "always"})
        cls.black, cls.white, cls.red = Value.create(
            [
                {"name": "SpecBlack", "attribute_id": cls.color.id},
                {"name": "SpecWhite", "attribute_id": cls.color.id},
                {"name": "SpecRed", "attribute_id": cls.color.id, "visibility": "hidden"},
            ]
        )
        # no_variant attribute with one hidden value: the comparison page falls back on the
        # values of the line for it.
        cls.finish = Attribute.create({"name": "Specs Finish", "create_variant": "no_variant"})
        cls.matte, cls.glossy = Value.create(
            [
                {"name": "SpecMatte", "attribute_id": cls.finish.id},
                {"name": "SpecGlossy", "attribute_id": cls.finish.id, "visibility": "hidden"},
            ]
        )
        # Attributes with only hidden values on the product, alone in their category: no row
        # and no category header.
        cls.secret, cls.secret_multi = Attribute.create(
            [
                {"name": name, "create_variant": "no_variant", "category_id": cls.category_secret.id}
                for name in ("Specs Secret", "Specs Multi Secret")
            ]
        )
        secret_values = Value.create(
            [
                {"name": f"SpecSecretValue{index}", "attribute_id": attribute.id, "visibility": "hidden"}
                for index, attribute in enumerate((cls.secret, cls.secret_multi, cls.secret_multi))
            ]
        )

        cls.template = cls.env["product.template"].create(
            {
                "name": "Specs Test Case",
                "is_published": True,
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(values.ids)]})
                    for attribute, values in (
                        (cls.color, cls.black | cls.white | cls.red),
                        (cls.finish, cls.matte | cls.glossy),
                        (cls.secret, secret_values[0]),
                        (cls.secret_multi, secret_values[1:]),
                    )
                ],
            }
        )

    def _variant(self, value):
        return self.template.product_variant_ids.filtered(
            lambda p: value in p.product_template_attribute_value_ids.product_attribute_value_id
        )

    def _specifications(self, template):
        response = self.url_open(template.website_url)
        self.assertEqual(response.status_code, 200)
        start = response.text.find('id="product_full_spec"')
        return response.text[start : response.text.find("</section>", start)] if start != -1 else ""

    def test_specifications_categories(self):
        categories = self.template.valid_product_template_attribute_line_ids._prepare_categories_for_display()
        self.assertNotIn(self.category_secret, categories)
        lines = categories[self.env["product.attribute.category"]]
        self.assertEqual(lines.attribute_id, self.color | self.finish)

    def test_specifications_page_values(self):
        specs = self._specifications(self.template)
        for visible in ("SpecBlack", "SpecWhite", "SpecMatte"):
            self.assertIn(visible, specs)
        for hidden in ("SpecRed", "SpecGlossy", "SpecSecretValue", "Specs Secret", "Specs Multi Secret"):
            self.assertNotIn(hidden, specs)

    def test_specifications_page_no_empty_category(self):
        self.assertNotIn("SpecSecretCategory", self._specifications(self.template))

    def test_specifications_page_nothing_to_show(self):
        # every value of the product is hidden: no Specifications section at all
        template = self.env["product.template"].create(
            {
                "name": "Specs All Hidden",
                "is_published": True,
                "attribute_line_ids": [
                    Command.create({"attribute_id": self.finish.id, "value_ids": [Command.set(self.glossy.ids)]})
                ],
            }
        )
        self.assertEqual(self._specifications(template), "")

    def test_comparison_values(self):
        black, red = self._variant(self.black), self._variant(self.red)
        attributes = (black | red)._prepare_categories_for_display()[self.env["product.attribute.category"]]
        self.assertEqual(attributes[self.color][black].product_attribute_value_id, self.black)
        self.assertFalse(attributes[self.color][red], "The hidden variant value must not be listed")
        self.assertEqual(attributes[self.finish][black], self.matte)

    def test_comparison_no_empty_rows(self):
        categories = self._variant(self.black)._prepare_categories_for_display()
        self.assertNotIn(self.category_secret, categories)
        # the only variant compared has the hidden value: the attribute has nothing to show
        attributes = self._variant(self.red)._prepare_categories_for_display()[self.env["product.attribute.category"]]
        self.assertNotIn(self.color, attributes)

    def _compare_page(self):
        products = self._variant(self.black) | self._variant(self.white)
        response = self.url_open("/shop/compare?products=" + ",".join(str(i) for i in products.ids))
        self.assertEqual(response.status_code, 200)
        return response.text

    def test_comparison_page_values(self):
        html = self._compare_page()
        self.assertIn("SpecMatte", html)
        for hidden in ("SpecGlossy", "SpecSecretValue"):
            self.assertNotIn(hidden, html)

    def test_comparison_page_no_empty_rows(self):
        html = self._compare_page()
        for hidden in ("Specs Secret", "Specs Multi Secret", "SpecSecretCategory"):
            self.assertNotIn(hidden, html)
