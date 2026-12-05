# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleTransferUom(TransactionCase):
    """SALETRANSFER-001: the transfer demand is computed in one unit (the product unit) and
    only from the stock that is not committed to other orders."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # a dedicated company, so the "other" warehouse found by prepare_transfer is ours
        cls.company = cls.env["res.company"].create({"name": "Sale Transfer UoM Co"})
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[cls.company.id]))
        cls.wh_sale = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.wh_source = cls.env["stock.warehouse"].create(
            {"name": "Source WH", "code": "SRCU", "company_id": cls.company.id}
        )
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.partner = cls.env["res.partner"].create({"name": "Sale Transfer Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Sale Transfer Product", "is_storable": True, "uom_id": cls.uom_unit.id}
        )

    def _stock(self, warehouse, qty):
        self.env["stock.quant"]._update_available_quantity(self.product, warehouse.lot_stock_id, qty)

    def _confirm(self, lines, warehouse=None):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "company_id": self.company.id,
                "warehouse_id": (warehouse or self.wh_sale).id,
                "order_line": [
                    (0, 0, {"product_id": self.product.id, "product_uom_qty": qty, "product_uom": uom.id})
                    for qty, uom in lines
                ],
            }
        )
        order.with_context(confirm_transfer=False).action_confirm()
        return order

    def _transfer_moves(self, order):
        return self.env["stock.move"].search(
            [
                ("picking_id.origin", "=", order.name),
                ("location_id", "child_of", self.wh_source.view_location_id.id),
            ]
        )

    def test_shortage_in_dozens_is_transferred_in_product_unit(self):
        self._stock(self.wh_sale, 6)
        self._stock(self.wh_source, 100)

        order = self._confirm([(1, self.uom_dozen)])

        moves = self._transfer_moves(order)
        self.assertRecordValues(moves, [{"product_uom": self.uom_unit.id, "product_uom_qty": 6.0}])

    def test_transfer_never_exceeds_source_stock_for_repeated_lines(self):
        self._stock(self.wh_sale, 6)
        self._stock(self.wh_source, 10)

        order = self._confirm([(1, self.uom_dozen), (1, self.uom_dozen)])

        moves = self._transfer_moves(order)
        self.assertTrue(all(move.product_uom == self.uom_unit for move in moves))
        # missing: 24 - 6 = 18 units, but only 10 units are available at the source
        self.assertEqual(sum(moves.mapped("product_uom_qty")), 10.0)

    def test_stock_reserved_for_other_orders_is_not_cover(self):
        self._stock(self.wh_sale, 10)
        self._stock(self.wh_source, 100)
        # the 10 units of the sale warehouse are reserved for another delivery
        other = self._confirm([(10, self.uom_unit)])
        self.assertFalse(self._transfer_moves(other))
        self.assertEqual(other.picking_ids.move_ids.quantity, 10.0)

        order = self._confirm([(5, self.uom_unit)])

        moves = self._transfer_moves(order)
        self.assertEqual(sum(moves.mapped("product_uom_qty")), 5.0)

    def test_no_transfer_when_free_stock_covers_the_order(self):
        self._stock(self.wh_sale, 10)
        self._stock(self.wh_source, 100)

        # the forecast after confirmation is 4: the order itself must not be counted as missing
        order = self._confirm([(6, self.uom_unit)])

        self.assertFalse(self._transfer_moves(order))

    def test_repeated_lines_transfer_only_the_missing_quantity(self):
        self._stock(self.wh_sale, 10)
        self._stock(self.wh_source, 100)

        order = self._confirm([(6, self.uom_unit), (6, self.uom_unit)])

        moves = self._transfer_moves(order)
        self.assertEqual(sum(moves.mapped("product_uom_qty")), 2.0)

    def test_source_stock_reserved_for_other_orders_is_not_transferred(self):
        self._stock(self.wh_source, 10)
        # the 10 units of the source warehouse are reserved for a delivery from the source
        self._confirm([(10, self.uom_unit)], warehouse=self.wh_source)

        order = self._confirm([(5, self.uom_unit)])

        self.assertFalse(self._transfer_moves(order))

    def _confirm_with_context(self, qty, **context):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "company_id": self.company.id,
                "warehouse_id": self.wh_sale.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": qty})],
            }
        )
        order.with_context(**context).action_confirm()
        return order

    def test_auto_confirm_validates_the_transfer(self):
        """SALETRANSFER-003: the automatic validation works on 18.0 (no quantity_done)."""
        self._stock(self.wh_source, 100)
        self.wh_source.auto_confirm_transfer = True

        order = self._confirm_with_context(5)

        moves = self._transfer_moves(order)
        self.assertEqual(moves.picking_id.state, "done")
        self.assertEqual(sum(moves.mapped("quantity")), 5.0)

    def test_transfer_grouped_with_the_delivery(self):
        self._stock(self.wh_source, 100)
        self.wh_sale.group_transfer_with_delivery = True

        order = self._confirm_with_context(5, confirm_transfer=False)

        moves = self._transfer_moves(order)
        self.assertTrue(order.procurement_group_id)
        self.assertEqual(moves.group_id, order.procurement_group_id)
