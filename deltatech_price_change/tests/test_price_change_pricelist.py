# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPriceChangePricelist(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.template = cls.env["product.template"].create({"name": "Test pricelist change", "list_price": 50})
        cls.variant = cls.template.product_variant_id
        cls.pricelist = cls.env["product.pricelist"].create({"name": "Test price change pricelist"})
        cls.Item = cls.env["product.pricelist.item"]

    def _rule(self, min_quantity, price, **vals):
        values = {
            "pricelist_id": self.pricelist.id,
            "compute_price": "fixed",
            "min_quantity": min_quantity,
            "fixed_price": price,
        }
        values.update(vals)
        return self.Item.create(values)

    def _variant_rule(self, min_quantity, price):
        return self._rule(min_quantity, price, applied_on="0_product_variant", product_id=self.variant.id)

    def _template_rule(self, min_quantity, price):
        return self._rule(min_quantity, price, applied_on="1_product", product_tmpl_id=self.template.id)

    def _confirm(self, new_price, use_product_template=False):
        line = {"pricelist_id": self.pricelist.id, "new_price": new_price}
        if use_product_template:
            line["product_template_id"] = self.template.id
        else:
            line["product_id"] = self.variant.id
        change = self.env["product.price.change"].create(
            {"type": "pricelist", "use_product_template": use_product_template, "line_ids": [(0, 0, line)]}
        )
        change.action_confirm()
        return change

    def _price(self, quantity):
        return self.pricelist._get_product_price(self.variant, quantity)

    def test_variant_change_keeps_quantity_tier(self):
        base = self._variant_rule(0, 100)
        tier = self._variant_rule(10, 80)
        self._confirm(110)
        self.assertTrue(base.exists())
        self.assertEqual(base.fixed_price, 110)
        self.assertTrue(tier.exists())
        self.assertEqual(self._price(1), 110)
        self.assertEqual(self._price(10), 80)

    def test_template_change_keeps_variant_override(self):
        self._template_rule(0, 100)
        tier = self._template_rule(10, 90)
        override = self._variant_rule(0, 75)
        self._confirm(120, use_product_template=True)
        self.assertTrue(tier.exists())
        self.assertTrue(override.exists())
        self.assertEqual(self._price(1), 75)
        rules = self.Item.search(
            [("pricelist_id", "=", self.pricelist.id), ("applied_on", "=", "1_product"), ("min_quantity", "<=", 1)]
        )
        self.assertEqual(rules.mapped("fixed_price"), [120])

    def test_change_creates_rule_when_missing(self):
        tier = self._variant_rule(10, 80)
        self._confirm(110)
        self.assertTrue(tier.exists())
        self.assertEqual(self._price(1), 110)
        self.assertEqual(self._price(10), 80)

    def test_change_replaces_duplicate_ordinary_rules(self):
        self._variant_rule(0, 100)
        self._variant_rule(1, 95)
        self._confirm(110)
        rules = self.Item.search([("pricelist_id", "=", self.pricelist.id), ("product_id", "=", self.variant.id)])
        self.assertEqual(rules.mapped("fixed_price"), [110])
