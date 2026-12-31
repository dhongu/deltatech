# Copyright (C) 2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPostponed(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.stock_location = cls.warehouse.lot_stock_id
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        cls.product = cls.env["product.product"].create({"name": "Test Postponed", "is_storable": True})
        cls.env["stock.quant"]._update_available_quantity(cls.product, cls.stock_location, 10)

    def _picking(self):
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.warehouse.out_type_id.id,
                "location_id": self.stock_location.id,
                "location_dest_id": self.customer_location.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 2,
                            "location_id": self.stock_location.id,
                            "location_dest_id": self.customer_location.id,
                        },
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        return picking

    def test_postponed_waits_and_blocks_validation(self):
        picking = self._picking()
        self.assertEqual(picking.state, "assigned")
        picking.postponed = True
        self.assertEqual(picking.state, "waiting")
        picking.move_ids.quantity = 2
        picking.move_ids.picked = True
        with self.assertRaisesRegex(UserError, "postponed"):
            picking.button_validate()
        picking.postponed = False
        self.assertEqual(picking.state, "assigned")
        picking.button_validate()
        self.assertEqual(picking.state, "done")

    def test_default_from_picking_type(self):
        self.warehouse.out_type_id.postponed = True
        picking = (
            self.env["stock.picking"]
            .with_context(default_picking_type_id=self.warehouse.out_type_id.id)
            .create(
                {
                    "picking_type_id": self.warehouse.out_type_id.id,
                    "location_id": self.stock_location.id,
                    "location_dest_id": self.customer_location.id,
                }
            )
        )
        self.assertTrue(picking.postponed)
