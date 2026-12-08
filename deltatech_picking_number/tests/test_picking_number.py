# tests/test_stock_picking.py

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestStockPicking(TransactionCase):
    def setUp(self):
        super().setUp()

        # Define the company
        self.company = self.env.ref("base.main_company")

        # Create a sequence for request numbers
        self.sequence = self.env["ir.sequence"].create(
            {
                "name": "Test Sequence",
                "implementation": "standard",
                "prefix": "REQ/",
                "padding": 5,
                "number_increment": 1,
                "number_next": 1,
                "company_id": self.company.id,
            }
        )

        # Create a test picking type
        self.picking_type = self.env["stock.picking.type"].create(
            {
                "name": "Test Picking Type",
                "code": "incoming",
                "sequence_code": "IN",
                "request_sequence_id": self.sequence.id,
                "company_id": self.company.id,
            }
        )

        # Create a test stock picking
        self.stock_picking = self.env["stock.picking"].create(
            {
                "name": "Test Picking",
                "location_id": self.env.ref("stock.stock_location_stock").id,
                "location_dest_id": self.env.ref("stock.stock_location_stock").id,
                "picking_type_id": self.picking_type.id,
            }
        )

    def test_action_get_number(self):
        # Test that the request number is generated correctly
        self.stock_picking.action_get_number()
        self.assertTrue(self.stock_picking.request_number, "Request number was not generated.")
        self.assertTrue(self.stock_picking.name.startswith("REQ/"), "Request number prefix is incorrect.")

    def test_unlink_with_request_number(self):
        # Test that unlink raises an error when the picking has a request number
        self.stock_picking.action_get_number()
        with self.assertRaises(UserError):
            self.stock_picking.unlink()

    def test_unlink_without_request_number(self):
        # Test that unlink works when the picking does not have a request number
        self.stock_picking.unlink()
        self.assertFalse(
            self.env["stock.picking"].search([("id", "=", self.stock_picking.id)]), "Stock picking was not deleted."
        )

    def test_action_get_number_multi(self):
        # Test that each picking of a recordset gets its own request number
        other_picking = self.stock_picking.copy({"name": "Test Picking 2"})
        pickings = self.stock_picking | other_picking
        pickings.action_get_number()
        self.assertTrue(all(pickings.mapped("request_number")), "Request number was not generated for all pickings.")
        self.assertNotEqual(self.stock_picking.request_number, other_picking.request_number)

    def _create_numbered_delivery(self, qty=10.0):
        product = self.env["product.product"].create({"name": "Picking Number Product", "is_storable": True})
        stock_location = self.env.ref("stock.stock_location_stock")
        customer_location = self.env.ref("stock.stock_location_customers")
        self.env["stock.quant"]._update_available_quantity(product, stock_location, qty)
        out_type = self.env["stock.picking.type"].create(
            {
                "name": "Test Delivery Type",
                "code": "outgoing",
                "sequence_code": "TOUT",
                "request_sequence_id": self.sequence.id,
                "default_location_src_id": stock_location.id,
                "default_location_dest_id": customer_location.id,
                "company_id": self.company.id,
            }
        )
        picking = self.env["stock.picking"].create(
            {
                "location_id": stock_location.id,
                "location_dest_id": customer_location.id,
                "picking_type_id": out_type.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "product_uom_qty": qty,
                            "location_id": stock_location.id,
                            "location_dest_id": customer_location.id,
                        },
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        picking.action_get_number()
        self.assertTrue(picking.request_number)
        return picking

    def _assert_fresh_copy(self, original, copy):
        self.assertTrue(copy)
        self.assertFalse(copy.request_number, "The copy inherited the request number.")
        self.assertNotEqual(copy.name, original.request_number)
        self.assertTrue(copy.has_request_sequence)
        copy.action_get_number()
        self.assertTrue(copy.request_number, "The copy could not be numbered.")
        self.assertNotEqual(copy.request_number, original.request_number)

    def test_copy_does_not_inherit_request_number(self):
        self.stock_picking.action_get_number()
        duplicate = self.stock_picking.copy()
        self.assertFalse(duplicate.request_number, "The duplicate inherited the request number.")
        duplicate.unlink()
        self.assertFalse(duplicate.exists(), "The duplicate could not be deleted.")

    def test_backorder_does_not_inherit_request_number(self):
        picking = self._create_numbered_delivery(qty=10.0)
        picking.move_ids.quantity = 4.0
        res = picking.button_validate()
        wizard = self.env[res["res_model"]].with_context(**res["context"]).create({})
        wizard.process()
        backorder = picking.backorder_ids
        self.assertEqual(picking.state, "done")
        self._assert_fresh_copy(picking, backorder)

    def test_return_does_not_inherit_request_number(self):
        picking = self._create_numbered_delivery(qty=5.0)
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        return_wizard = (
            self.env["stock.return.picking"]
            .with_context(active_id=picking.id, active_ids=picking.ids, active_model="stock.picking")
            .create({})
        )
        return_wizard.product_return_moves.quantity = 5.0
        action = return_wizard.action_create_returns()
        return_picking = self.env["stock.picking"].browse(action["res_id"])
        self.assertFalse(return_picking.request_number, "The return inherited the request number.")
        self.assertNotEqual(return_picking.name, picking.request_number)

    def test_has_request_sequence(self):
        self.assertTrue(self.stock_picking.has_request_sequence)
        self.picking_type.request_sequence_id = False
        self.assertFalse(self.stock_picking.has_request_sequence)
