"""
Tests for creating/viewing Purchase Orders directly from Sale Orders.
"""

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, new_test_user
from odoo.tests.common import TransactionCase


class TestSalePurchaseOrder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test Customer",
                "customer_rank": 1,
            }
        )
        cls.vendor = cls.env["res.partner"].create(
            {
                "name": "Test Vendor",
                "supplier_rank": 1,
            }
        )
        # Purchasable product
        cls.product_buy = cls.env["product.product"].create(
            {
                "name": "Buyable Product",
                "uom_id": cls.uom_unit.id,
                "purchase_ok": True,
                "list_price": 100.0,
            }
        )
        # Non-purchasable product
        cls.product_not_buy = cls.env["product.product"].create(
            {
                "name": "Non-Buyable Product",
                "uom_id": cls.uom_unit.id,
                "purchase_ok": False,
                "list_price": 50.0,
            }
        )

    def _create_sale_order(self, lines):
        order_lines = [
            Command.create(
                {
                    "product_id": product.id,
                    "product_uom_qty": qty,
                    "product_uom_id": self.uom_unit.id,
                    "name": product.display_name,
                    "price_unit": product.list_price,
                }
            )
            for product, qty in lines
        ]
        return self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": order_lines,
            }
        )

    def test_action_create_purchase_order_prefills_lines(self):
        so = self._create_sale_order([(self.product_buy, 3)])

        action = so.action_create_rfq()

        # Validate action opens purchase order form in create mode with defaults
        self.assertIsInstance(action, dict)
        self.assertEqual(action.get("view_mode"), "form")
        ctx = action.get("context") or {}
        self.assertEqual(ctx.get("default_origin"), so.name)
        self.assertEqual(ctx.get("default_quote_id"), so.id)
        order_line_defaults = ctx.get("default_order_line") or []
        self.assertEqual(len(order_line_defaults), 1)
        # each default line is a (0, 0, values) triplet
        self.assertEqual(order_line_defaults[0][2]["product_id"], self.product_buy.id)
        self.assertEqual(order_line_defaults[0][2]["product_qty"], 3)

    def test_action_create_purchase_order_no_eligible_lines(self):
        so = self._create_sale_order([(self.product_not_buy, 2)])
        with self.assertRaises(UserError):
            so.action_create_rfq()

    def test_action_create_purchase_order_no_lines(self):
        so = self._create_sale_order([])
        with self.assertRaises(UserError):
            so.action_create_rfq()

    def test_action_view_purchase_orders_single_opens_form(self):
        so = self._create_sale_order([(self.product_buy, 1)])
        # Manually create a draft PO linked to the SO (vendor chosen manually)
        po = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "quote_id": so.id,
                "order_line": [
                    Command.create(
                        {
                            "name": self.product_buy.display_name,
                            "product_id": self.product_buy.id,
                            "product_qty": 1,
                            "product_uom_id": self.uom_unit.id,
                            "price_unit": 0.0,
                        }
                    )
                ],
            }
        )

        action = so.action_view_rfq()
        self.assertIsInstance(action, dict)
        # When only one PO exists, open its form directly
        self.assertEqual(action.get("res_id"), po.id)
        self.assertIn("form", (action.get("view_mode") or ""))

    def test_sale_form_without_purchase_access(self):
        """A salesman without purchase rights can open the sale order form (#3518)."""
        salesman = new_test_user(
            self.env,
            login="salesman_no_purchase",
            groups="base.group_user,sales_team.group_sale_salesman",
        )
        self.assertFalse(salesman.has_group("purchase.group_purchase_user"))
        so = self._create_sale_order([(self.product_buy, 1)])
        # "Own documents only" record rule: the salesman must own the order
        so.user_id = salesman
        so_as_salesman = so.with_user(salesman)

        # The RFQ fields and stat button are not exposed to this user
        arch = so_as_salesman.get_views([(False, "form")])["views"]["form"]["arch"]
        self.assertNotIn("rfq_count", arch)
        self.assertNotIn("action_view_rfq", arch)

        # Opening the form must not raise AccessError
        with Form(so_as_salesman) as form:
            self.assertEqual(form.partner_id, self.partner)
