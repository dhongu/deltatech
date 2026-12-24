from odoo import Command
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestBatchZeroPicked(TransactionCase):
    """A zero move left picked on an unprocessed transfer must not block the batch."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.picking_type = cls.env.ref("stock.picking_type_in")
        cls.supplier_location = cls.env.ref("stock.stock_location_suppliers")
        cls.product_1, cls.product_2, cls.product_lot = cls.env["product.product"].create(
            [
                {"name": "Batch product 1", "is_storable": True},
                {"name": "Batch product 2", "is_storable": True},
                {"name": "Batch product lot", "is_storable": True, "tracking": "lot"},
            ]
        )

    def _create_receipt(self, *lines):
        location_dest = self.picking_type.default_location_dest_id
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking_type.id,
                "location_id": self.supplier_location.id,
                "location_dest_id": location_dest.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_qty": quantity,
                            "location_id": self.supplier_location.id,
                            "location_dest_id": location_dest.id,
                        }
                    )
                    for product, quantity in lines
                ],
            }
        )
        picking.action_confirm()
        return picking

    def _create_processed(self):
        picking = self._create_receipt((self.product_1, 5))
        picking.move_ids.write({"quantity": 5, "picked": True})
        return picking

    def _create_unprocessed(self, reserved_product=None):
        """One reserved move, not picked, and one zero move that is still picked."""
        picking = self._create_receipt((reserved_product or self.product_1, 3), (self.product_2, 2))
        reserved_move, zero_move = picking.move_ids
        reserved_move.picked = False
        zero_move.write({"quantity": 0, "picked": True})
        self.assertEqual(reserved_move.quantity, 3)
        self.assertTrue(zero_move.picked)
        return picking

    def _create_batch(self, pickings):
        batch = self.env["stock.picking.batch"].create({"picking_ids": [Command.set(pickings.ids)]})
        batch.action_confirm()
        return batch

    def _check_mixed_batch(self, processed, unprocessed):
        batch = self._create_batch(processed | unprocessed)
        batch.action_done()
        self.assertEqual(set(processed.mapped("state")), {"done"})
        self.assertEqual(batch.state, "done")
        self.assertEqual(unprocessed.state, "assigned")
        self.assertFalse(unprocessed.batch_id)
        self.assertEqual(unprocessed.move_ids[0].quantity, 3)
        self.assertFalse(any(unprocessed.move_ids.mapped("picked")))

    def test_unprocessed_transfer_leaves_the_batch(self):
        self._check_mixed_batch(self._create_processed(), self._create_unprocessed())

    def test_unprocessed_transfer_leaves_the_batch_keep_pickings(self):
        self.env["ir.config_parameter"].sudo().set_param("deltatech_batch_keep_pickings", "True")
        self._check_mixed_batch(self._create_processed(), self._create_unprocessed())

    def test_several_processed_transfers(self):
        self._check_mixed_batch(self._create_processed() | self._create_processed(), self._create_unprocessed())

    def test_unprocessed_transfer_without_lot(self):
        self._check_mixed_batch(self._create_processed(), self._create_unprocessed(self.product_lot))

    def test_batch_without_processed_transfer_is_blocked(self):
        batch = self._create_batch(self._create_unprocessed() | self._create_unprocessed())
        with self.assertRaises(UserError):
            batch.action_done()

    def test_processed_transfer_keeps_zero_picked_move(self):
        """A processed transfer with a zero picked line still asks for a backorder."""
        picking = self._create_receipt((self.product_1, 5), (self.product_2, 2))
        processed_move, zero_move = picking.move_ids
        processed_move.write({"quantity": 5, "picked": True})
        zero_move.write({"quantity": 0, "picked": True})
        batch = self._create_batch(picking)
        action = batch.action_done()
        self.assertTrue(zero_move.picked)
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")
