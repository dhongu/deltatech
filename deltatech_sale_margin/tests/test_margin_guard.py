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
        params = cls.env["ir.config_parameter"].sudo()
        params.set_param("sale.margin_limit", "0")
        params.set_param("sale.margin_limit_check_validate", "0")
        cls.seller = cls.env["res.users"].create(
            {
                "name": "Margin guard seller",
                "login": "margin_guard_seller",
                "groups_id": [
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
                "is_storable": True,
                "list_price": 300.0,
                "standard_price": 250.0,
                "taxes_id": False,
            }
        )

    def _line(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 1})],
            }
        )
        self.env.flush_all()
        self.env.invalidate_all()
        return order.order_line.with_user(self.seller)

    def test_quantity_written_without_the_check_keeps_the_net_price(self):
        """A flow that skips the check changes the quantity, then the subtotal is read without
        that context: the check used to run inside the recomputation and store old subtotal /
        new quantity (or refuse a sale above cost)."""
        line = self._line()
        for quantity in (2, 3):
            line.with_context(ignore_price_check=True).write({"product_uom_qty": quantity})
            self.assertEqual(line.price_subtotal, 300.0 * quantity)
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(line.price_reduce_taxexcl, 300.0)
        self.assertFalse(line.order_id.price_warning_message)

    def test_sale_below_cost_is_still_blocked(self):
        line = self._line()
        with self.assertRaises(UserError):
            line.write({"price_unit": 200.0})
        with self.assertRaises(UserError):
            line.write({"product_uom_qty": 3, "price_unit": 200.0})

    def test_seller_without_access_to_the_cost_field(self):
        """The cost limited to the cost group on the field itself, as a customer module does."""
        line = self._line()
        field = self.env["sale.order.line"]._fields["purchase_price"]
        self.patch(field, "groups", "deltatech_sale_margin.group_sale_margin")
        self.env.invalidate_all()
        self.assertFalse(line.order_id.price_warning_message)
        self.env.invalidate_all()
        line.write({"name": "Changed by the seller"})
        self.env.invalidate_all()
        self.assertFalse(line.change_price_or_product({}))
        self.env.invalidate_all()
        # the check still judges the seller, not the superuser that read the cost
        with self.assertRaises(UserError):
            line.write({"price_unit": 200.0})
