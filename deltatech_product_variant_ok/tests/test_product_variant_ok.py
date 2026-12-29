# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.fields import Command
from odoo.tests import TransactionCase, tagged


class VariantOkCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "Variant OK size",
                "create_variant": "always",
                "value_ids": [Command.create({"name": name}) for name in ("S", "M", "L")],
            }
        )
        cls.template = cls._create_template("T-shirt")
        cls.small, cls.medium, cls.large = cls.template.product_variant_ids
        cls.simple = cls.env["product.product"].create({"name": "Simple product"})

    @classmethod
    def _create_template(cls, name, attribute=None, **vals):
        attribute = attribute or cls.attribute
        return cls.env["product.template"].create(
            {
                "name": name,
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids.ids)]})
                ],
                **vals,
            }
        )


@tagged("post_install", "-at_install")
class TestProductVariantOk(VariantOkCommon):
    def test_defaults(self):
        self.assertEqual(self.template.product_variant_ids.mapped("variant_sale_ok"), [True] * 3)
        self.assertEqual(self.template.product_variant_ids.mapped("variant_purchase_ok"), [True] * 3)

    def test_last_variant_unticks_template(self):
        (self.small | self.medium).variant_sale_ok = False
        self.assertTrue(self.template.sale_ok)
        self.large.variant_sale_ok = False
        self.assertFalse(self.template.sale_ok)
        self.assertTrue(self.template.purchase_ok, "The two checkboxes are independent")
        self.assertTrue(self.large.active)

        self.medium.variant_sale_ok = True
        self.assertTrue(self.template.sale_ok)
        self.assertFalse(self.small.variant_sale_ok, "Ticking a variant must not tick the others")

    def test_template_ticks_all_variants(self):
        self.small.variant_sale_ok = False
        self.template.write({"sale_ok": True})
        self.assertFalse(self.small.variant_sale_ok, "The value of the template did not change")
        self.template.sale_ok = False
        self.assertFalse(any(self.template.product_variant_ids.mapped("variant_sale_ok")))
        self.template.sale_ok = True
        self.assertTrue(all(self.template.product_variant_ids.mapped("variant_sale_ok")))

    def test_new_variants_follow_template(self):
        template = self._create_template("Not for sale", sale_ok=False)
        self.assertFalse(any(template.product_variant_ids.mapped("variant_sale_ok")))
        self.assertTrue(all(template.product_variant_ids.mapped("variant_purchase_ok")))
        self.assertFalse(template.sale_ok)

        self.small.variant_sale_ok = False
        value = self.env["product.attribute.value"].create({"name": "XL", "attribute_id": self.attribute.id})
        self.template.attribute_line_ids.value_ids = [Command.link(value.id)]
        self.assertEqual(len(self.template.product_variant_ids), 4)
        self.assertEqual(self.template.product_variant_ids.filtered(lambda p: not p.variant_sale_ok), self.small)

    def test_dynamic_template_stays_ticked(self):
        attribute = self.env["product.attribute"].create(
            {
                "name": "Dynamic",
                "create_variant": "dynamic",
                "value_ids": [Command.create({"name": name}) for name in ("A", "B")],
            }
        )
        template = self._create_template("Dynamic product", attribute)
        variant = template._create_product_variant(
            template.attribute_line_ids.product_template_value_ids[0], log_warning=True
        )
        variant.variant_sale_ok = False
        self.assertTrue(template.sale_ok, "Other combinations can still be created")

    def test_filter_retired(self):
        self.small.variant_sale_ok = False
        self.simple.sale_ok = False
        self.assertFalse(self.simple.variant_sale_ok)
        products = self.template.product_variant_ids | self.simple
        self.assertEqual(products._filter_retired("variant_sale_ok"), self.small)

    def test_combinations(self):
        self.small.variant_purchase_ok = False
        combination = self.small.product_template_attribute_value_ids
        template = self.template.with_context(variant_ok_fields=("variant_purchase_ok",))
        self.assertFalse(template._is_combination_possible(combination))
        self.assertTrue(template._is_combination_possible(self.medium.product_template_attribute_value_ids))
        self.assertIn(tuple(combination.ids), template._get_attribute_exclusions()["archived_combinations"])

    def test_init_from_template(self):
        self.template.with_context(skip_variant_ok_sync=True).sale_ok = False
        self.assertTrue(self.small.variant_sale_ok)
        self.env["product.product"]._init_variant_ok(["variant_sale_ok"])
        self.assertFalse(self.small.variant_sale_ok)
        self.assertTrue(self.simple.variant_sale_ok)
