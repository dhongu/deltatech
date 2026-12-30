# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from unittest import SkipTest
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.fields import Command
from odoo.tests import tagged
from odoo.tools.safe_eval import safe_eval

from odoo.addons.deltatech_product_variant_ok.tests.test_product_variant_ok import VariantOkCommon


class SaleVariantOkCommon(VariantOkCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Customer"})

    def _create_order(self, product):
        return self.env["sale.order"].create(
            {"partner_id": self.partner.id, "order_line": [Command.create({"product_id": product.id})]}
        )

    def _search_like_client(self, field_name, name="T-shirt", rental=False):
        """Search on an order line field with the domain that the web client receives and evaluates"""
        description = self.env["sale.order.line"].fields_get([field_name], ["domain", "relation"])[field_name]
        domain = description["domain"]
        if isinstance(domain, str):
            # `order_is_rental` is used by the domain of sale_renting
            domain = safe_eval(domain, {"company_id": self.env.company.id, "order_is_rental": rental})
        found = self.env[description["relation"]].name_search(name, domain, limit=None)
        return self.env[description["relation"]].browse(record_id for record_id, _name in found)


@tagged("post_install", "-at_install")
class TestSaleVariantOk(SaleVariantOkCommon):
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
        self.assertEqual(self._search_like_client("product_id") & variants, self.medium | self.large)
        found = Product.search(order._get_product_catalog_domain()) & variants
        self.assertEqual(found, self.medium | self.large)

    def test_search_product_template(self):
        """The Product column of the order searches templates, which do not have the checkbox of the variant"""
        self.small.variant_sale_ok = False
        self.assertIn(self.template, self._search_like_client("product_template_id"))
        self.template.product_variant_ids.variant_sale_ok = False
        self.assertNotIn(self.template, self._search_like_client("product_template_id"))
        self.medium.variant_sale_ok = True
        self.assertIn(self.template, self._search_like_client("product_template_id"))

    def test_search_keeps_company_check(self):
        other_company = self.env["res.company"].create({"name": "Other company"})
        self.template.company_id = other_company
        self.assertNotIn(self.template, self._search_like_client("product_template_id"))
        self.assertFalse(self._search_like_client("product_id") & self.template.product_variant_ids)

    def test_search_with_string_domain(self):
        """Other modules, such as sale_renting, return the standard domain as a string"""
        self.small.variant_sale_ok = False
        with patch.object(
            self.registry["sale.order.line"], "_domain_product_id", lambda self: "[('sale_ok', '=', True)]"
        ):
            variants = self._search_like_client("product_id") & self.template.product_variant_ids
            self.assertEqual(variants, self.medium | self.large)
            self.assertIn(self.template, self._search_like_client("product_template_id"))

    def test_configurator_starts_on_sellable_variant(self):
        combination = self.small.product_template_attribute_value_ids
        self.assertEqual(self.template._get_first_possible_combination(), combination)
        self.small.variant_sale_ok = False
        self.assertEqual(
            self.template._get_first_possible_combination(), self.medium.product_template_attribute_value_ids
        )
        self.assertFalse(self.template._is_combination_possible(combination))
        self.assertIn(tuple(combination.ids), self.template._get_attribute_exclusions()["archived_combinations"])


@tagged("post_install", "-at_install")
class TestSaleVariantOkRental(SaleVariantOkCommon):
    """Products that are only rented: `rent_ok` is ticked and `sale_ok` is not"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if "rent_ok" not in cls.env["product.template"]._fields:
            raise SkipTest("sale_renting is not installed")
        cls.rental_template = cls._create_template("Rental bike", sale_ok=False, rent_ok=True)
        cls.rental_variants = cls.rental_template.product_variant_ids

    def _create_rental_order(self, product):
        return self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "is_rental_order": True,
                "order_line": [Command.create({"product_id": product.id})],
            }
        )

    def test_rental_only_accepted_on_rental_order(self):
        self.assertFalse(any(self.rental_variants.mapped("variant_sale_ok")))
        self.assertTrue(self._create_rental_order(self.rental_variants[0]))

    def test_rental_only_refused_on_sales_order(self):
        with self.assertRaisesRegex(ValidationError, "Rental bike"):
            self._create_order(self.rental_variants[0])

    def test_retired_variant_refused_on_rental_order(self):
        """The product is still sold: the variant was retired on purpose"""
        self.template.rent_ok = True
        self.small.variant_sale_ok = False
        with self.assertRaisesRegex(ValidationError, "T-shirt"):
            self._create_rental_order(self.small)
        self.assertTrue(self._create_rental_order(self.medium))
        found = self._search_like_client("product_id", rental=True) & self.template.product_variant_ids
        self.assertEqual(found, self.medium | self.large)

    def test_rental_only_search(self):
        for rental in (True, False):
            templates = self._search_like_client("product_template_id", "Rental bike", rental)
            variants = self._search_like_client("product_id", "Rental bike", rental)
            self.assertEqual(self.rental_template in templates, rental)
            self.assertEqual(variants & self.rental_variants, self.rental_variants if rental else variants.browse())

    def test_rental_only_catalog(self):
        order = self._create_rental_order(self.medium)
        found = self.env["product.product"].search(order._get_product_catalog_domain())
        self.assertEqual(found & self.rental_variants, self.rental_variants)

    def test_rental_only_configurator(self):
        combination = self.rental_variants[0].product_template_attribute_value_ids
        self.assertTrue(self.rental_template._is_combination_possible(combination))
        self.assertFalse(self.rental_template._get_attribute_exclusions()["archived_combinations"])
        self.assertTrue(self.rental_template._get_first_possible_variant_id())
        self.rental_template.rent_ok = False
        self.assertFalse(self.rental_template._is_combination_possible(combination))
        self.assertFalse(self.rental_template._get_first_possible_variant_id())
