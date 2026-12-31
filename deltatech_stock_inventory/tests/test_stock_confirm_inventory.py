# ©  2015-2025 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com>
# See README.rst file on addons root folder for license details

from odoo import fields
from odoo.tests.common import TransactionCase


class TestStockConfirmInventory(TransactionCase):
    def setUp(self):
        super().setUp()
        # Create location
        self.location = self.env["stock.location"].create({"name": "Test Location", "usage": "internal"})
        # Create a storable product
        self.product = self.env["product.product"].create(
            {
                "name": "Confirm Inv Product",
                "is_storable": True,
                "standard_price": 10.0,
            }
        )
        # Put some stock to have quants and qty_available
        self.env["stock.quant"].create(
            {
                "product_id": self.product.id,
                "location_id": self.location.id,
                "quantity": 5.0,
            }
        )
        # Create an inventory with a line so that wizard can compute last inventory
        self.inventory = self.env["stock.inventory"].create(
            {
                "name": "INV/CONFIRM",
                "date": fields.Datetime.now(),
                "location_ids": [(6, 0, [self.location.id])],
                "state": "confirm",
            }
        )
        self.inventory.action_start()
        self.env["stock.inventory.line"].create(
            {
                "inventory_id": self.inventory.id,
                "product_id": self.product.id,
                "location_id": self.location.id,
                "product_qty": 5.0,
                "is_ok": True,
            }
        )
        self.inventory.action_validate()

    def test_confirm_inventory_wizard_flow(self):
        # Create wizard with context on product template
        wiz = (
            self.env["stock.confirm.inventory"]
            .with_context(active_id=self.product.product_tmpl_id.id, active_model="product.template")
            .create(
                {
                    "location_id": self.location.id,
                }
            )
        )
        # Trigger onchange/compute to fill fields
        wiz._onchange_product_tmpl_id()
        # Ensure the wizard computed fields without error
        self.assertTrue(wiz.last_inventory_id, "Wizard should compute last inventory")
        self.assertTrue(wiz.last_inventory_date, "Wizard should compute last inventory date")
        # Calling confirm should not raise and should act on quants
        wiz.confirm_actual_inventory()

    def test_confirm_inventory_from_product_variant_context(self):
        # Create wizard with context on product.product
        wiz = (
            self.env["stock.confirm.inventory"]
            .with_context(active_id=self.product.id, active_model="product.product")
            .create({"location_id": self.location.id})
        )
        wiz._onchange_product_tmpl_id()
        self.assertEqual(wiz.product_tmpl_id, self.product.product_tmpl_id)
        wiz.confirm_actual_inventory()

    def test_confirm_inventory_keeps_lots(self):
        # issue #3673: two lots in the same location must not become duplicate lines
        product = self.env["product.product"].create(
            {"name": "Lot Product", "is_storable": True, "tracking": "lot", "standard_price": 3.0}
        )
        quants = self.env["stock.quant"]
        for name, qty in (("LOT-A", 2.0), ("LOT-B", 4.0)):
            lot = self.env["stock.lot"].create({"name": name, "product_id": product.id})
            quants |= self.env["stock.quant"].create(
                {"product_id": product.id, "location_id": self.location.id, "lot_id": lot.id, "quantity": qty}
            )
        quants.action_confirm_inventory()
        lines = self.env["stock.inventory.line"].search([("product_id", "=", product.id)])
        self.assertEqual(len(lines), 2)
        self.assertEqual(set(lines.mapped("prod_lot_id.name")), {"LOT-A", "LOT-B"})

    def test_inverse_loc_without_context(self):
        # issue #3581: the position is saved without the warehouse context
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        self.product.product_tmpl_id.loc_rack = "R9"
        pos = self.env["product.warehouse.location"].search(
            [("product_id", "=", self.product.product_tmpl_id.id), ("warehouse_id", "=", warehouse.id)]
        )
        self.assertEqual(pos.loc_rack, "R9")
