# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.deltatech_product_variant_ok.tests.test_product_variant_ok import VariantOkCommon


@tagged("post_install", "-at_install")
class TestSaleVariantOk(VariantOkCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Customer"})

    def _create_order(self, product):
        return self.env["sale.order"].create(
            {"partner_id": self.partner.id, "order_line": [Command.create({"product_id": product.id})]}
        )

    def test_new_line_refused(self):
        self.small.variant_sale_ok = False
        with self.assertRaisesRegex(ValidationError, "T-shirt"):
            self._create_order(self.small)
        order = self._create_order(self.medium)
        with self.assertRaises(ValidationError):
            order.order_line.product_id = self.small

    def test_existing_order_not_affected(self):
        order = self._create_order(self.small)
        self.small.variant_sale_ok = False
        order.order_line.product_uom_qty = 5
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_simple_product_like_standard(self):
        self.simple.sale_ok = False
        self.assertTrue(self._create_order(self.simple))

    def test_domains(self):
        self.small.variant_sale_ok = False
        variants = self.template.product_variant_ids
        Product = self.env["product.product"]
        order = self._create_order(self.medium)
        domain = order.order_line._fields["product_id"].domain(order.order_line)
        self.assertEqual(variants.filtered_domain(domain), self.medium | self.large)
        found = Product.search(order._get_product_catalog_domain()) & variants
        self.assertEqual(found, self.medium | self.large)

    def test_configurator_starts_on_sellable_variant(self):
        combination = self.small.product_template_attribute_value_ids
        self.assertEqual(self.template._get_first_possible_combination(), combination)
        self.small.variant_sale_ok = False
        self.assertEqual(
            self.template._get_first_possible_combination(), self.medium.product_template_attribute_value_ids
        )
        self.assertFalse(self.template._is_combination_possible(combination))
        self.assertIn(tuple(combination.ids), self.template._get_attribute_exclusions()["archived_combinations"])
