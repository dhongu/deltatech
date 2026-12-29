# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from lxml import etree

from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.deltatech_product_variant_ok.tests.test_product_variant_ok import VariantOkCommon


@tagged("post_install", "-at_install")
class TestPurchaseVariantOk(VariantOkCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Vendor"})

    def _create_order(self, product):
        return self.env["purchase.order"].create(
            {"partner_id": self.partner.id, "order_line": [Command.create({"product_id": product.id})]}
        )

    def test_confirmation_refused(self):
        self.small.variant_purchase_ok = False
        order = self._create_order(self.small)
        self.assertEqual(order.state, "draft", "Replenishment can still create the draft")
        with self.assertRaisesRegex(UserError, "T-shirt"):
            order.button_confirm()
        order.order_line.product_id = self.medium
        order.button_confirm()
        self.assertEqual(order.state, "purchase")

    def test_simple_product_like_standard(self):
        self.simple.purchase_ok = False
        order = self._create_order(self.simple)
        order.button_confirm()
        self.assertEqual(order.state, "purchase")

    def test_catalog(self):
        self.small.variant_purchase_ok = False
        order = self._create_order(self.medium)
        found = self.env["product.product"].search(order._get_product_catalog_domain())
        self.assertEqual(found & self.template.product_variant_ids, self.medium | self.large)

    def test_view_domains(self):
        arch = etree.fromstring(self.env["purchase.order"].get_view(view_type="form")["arch"])
        fields = arch.xpath("//field[@name='order_line']//field[@name='product_id'][@domain]")
        self.assertEqual(len(fields), 2)
        for field in fields:
            self.assertIn("variant_purchase_ok", field.get("domain"))

    def test_onchange_uses_purchase_checkbox(self):
        """The purchase grid ignores the variants retired from sales and hides those retired from purchases"""
        if "grid" not in self.env["purchase.order"]._fields:
            self.skipTest("purchase_product_matrix is not installed")
        self.small.variant_purchase_ok = False
        self.medium.variant_sale_ok = False
        order = self.env["purchase.order"]
        values = {"partner_id": self.partner.id, "grid_product_tmpl_id": self.template.id, "order_line": []}
        spec = {"partner_id": {}, "grid_product_tmpl_id": {}, "grid": {}, "order_line": {}}
        grid = order.onchange(values, ["grid_product_tmpl_id"], spec)["value"]["grid"]
        self.assertEqual(grid.count('"is_possible_combination": false'), 1)
