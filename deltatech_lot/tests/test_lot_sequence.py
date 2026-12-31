from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestLotSequence(TransactionCase):
    """Product lot sequence and numbering gaps (#3952)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.picking_type = cls.env.ref("stock.picking_type_in")
        cls.picking_type.use_create_lots = True
        cls.supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.stock = cls.picking_type.default_location_dest_id
        cls.product = cls.env["product.product"].create(
            {"name": "Lot seq product", "type": "consu", "is_storable": True, "tracking": "lot"}
        )

    def _picking(self, product, lot=None):
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking_type.id,
                "location_id": self.supplier.id,
                "location_dest_id": self.stock.id,
            }
        )
        vals = {
            "product_id": product.id,
            "location_id": self.supplier.id,
            "location_dest_id": self.stock.id,
            "picking_id": picking.id,
            "quantity": 1.0,
        }
        if lot:
            vals["lot_id"] = lot.id
        self.env["stock.move.line"].create(vals)
        return picking

    def test_product_sequence_is_used(self):
        self.product.product_tmpl_id.serial_prefix_format = "PFX-"
        sequence = self.product.lot_sequence_id
        self.assertEqual(sequence.prefix, "PFX-")
        expected = sequence.get_next_char(sequence.number_next_actual)
        picking = self._picking(self.product)
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        # after validation the lot is created from the generated name
        self.assertEqual(picking.move_line_ids.lot_id.name, expected)
        self.assertTrue(expected.startswith("PFX-"))

    def test_line_with_lot_does_not_consume_number(self):
        sequence = self.env["ir.sequence"].search([("code", "=", "stock.lot.serial")], limit=1)
        before = sequence.number_next_actual
        lot = self.env["stock.lot"].create({"name": "EXISTING-LOT", "product_id": self.product.id})
        picking = self._picking(self.product, lot=lot)
        picking.button_validate()
        self.assertEqual(sequence.number_next_actual, before)

    def test_no_number_when_type_does_not_create_lots(self):
        self.picking_type.use_create_lots = False
        picking = self._picking(self.product)
        picking.button_validate()
        self.assertFalse(picking.move_line_ids.lot_name)
