# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMarginGuard(TransactionCase):
    """The below-cost check must not change the prices it reads, and must work for a seller who
    has no access to the cost. The tests run as such a seller, outside the bypass groups."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.sale_margin_check_mode = "block"
        params = cls.env["ir.config_parameter"].sudo()
        params.set_str("sale.margin_limit", "0")
        params.set_str("sale.margin_limit_check_validate", "0")
        cls.seller = cls.env["res.users"].create(
            {
                "name": "Margin guard seller",
                "login": "margin_guard_seller",
                "group_ids": [
                    (
                        6,
                        0,
                        [
                            cls.env.ref("base.group_user").id,
                            cls.env.ref("sales_team.group_sale_salesman_all_leads").id,
                        ],
                    )
                ],
            }
        )
        cls.partner = cls.env["res.partner"].create({"name": "Margin guard customer"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Margin guard product",
                "type": "consu",
                "list_price": 300.0,
                "standard_price": 250.0,
                "taxes_id": False,
            }
        )

    def _line(self, **values):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 1, **values})],
            }
        )
        self.env.flush_all()
        self.env.invalidate_all()
        return order.order_line.with_user(self.seller)

    def _restrict_cost(self):
        """The cost and the margin limited to the cost group on the field itself, as a customer
        module does."""
        for name in ("purchase_price", "margin", "margin_percent"):
            field = self.env["sale.order.line"]._fields[name]
            self.patch(field, "groups", "deltatech_sale_margin.group_sale_margin")
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertFalse(self.seller.has_group("deltatech_sale_margin.group_sale_margin"))

    def test_quantity_written_without_the_check_keeps_the_net_price(self):
        """A flow that skips the check changes the quantity, then the subtotal is read without
        that context."""
        line = self._line()
        for quantity in (2, 3):
            line.with_context(ignore_price_check=True).write({"product_uom_qty": quantity})
            self.assertEqual(line.price_subtotal, 300.0 * quantity)
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(line.price_reduce_taxexcl, 300.0)
        self.assertFalse(line.order_id.price_warning_message)

    def test_discount_written_by_the_price_computation_keeps_the_net_price(self):
        """A module writes the discount from the price computation: the check then runs inside the
        recomputation of the amounts, where it used to store old subtotal / new quantity (or
        refuse a sale above cost)."""
        line = self._line()
        line_class = self.env.registry["sale.order.line"]
        compute_price_unit = line_class._compute_price_unit

        def _compute_price_unit(records):
            compute_price_unit(records)
            for record in records:
                record.write({"discount": 0.0})

        self.patch(line_class, "_compute_price_unit", _compute_price_unit)
        for quantity in (2, 3):
            line.with_context(ignore_price_check=True).write({"product_uom_qty": quantity})
            self.assertEqual(line.price_subtotal, 300.0 * quantity)
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(line.price_reduce_taxexcl, 300.0)

    def test_sale_below_cost_is_still_blocked(self):
        line = self._line()
        with self.assertRaises(UserError):
            line.write({"price_unit": 200.0})
        with self.assertRaises(UserError):
            line.write({"product_uom_qty": 3, "price_unit": 200.0})

    def test_seller_without_access_to_the_cost_field(self):
        line = self._line()
        self._restrict_cost()
        self.assertFalse(line.order_id.price_warning_message)
        self.env.invalidate_all()
        line.write({"name": "Changed by the seller"})
        self.env.invalidate_all()
        self.assertFalse(line.change_price_or_product())
        self.env.invalidate_all()
        # the check still judges the seller, not the superuser that read the cost
        with self.assertRaises(UserError):
            line.write({"price_unit": 200.0})

    def test_confirm_below_cost_without_access_to_the_cost_field(self):
        self.env.company.sale_margin_check_mode = "warn"
        line = self._line(price_unit=200.0)
        self._restrict_cost()
        order = line.order_id
        self.assertTrue(line.margin_below_limit)
        order.action_confirm()
        self.assertEqual(order.state, "sale")
        self.assertTrue(order.sudo().message_ids.filtered(lambda m: "Sold below cost" in (m.body or "")))
