# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestInventoryCancelQuants(TransactionCase):
    """Anularea unui inventar in lucru renunta si la numararea scrisa pe quant-uri (#4115)."""

    def setUp(self):
        super().setUp()
        self.location = self.env["stock.location"].create({"name": "Test cancel", "usage": "internal"})
        self.product = self.env["product.product"].create({"name": "Test cancel", "is_storable": True})
        self.env["stock.quant"]._update_available_quantity(self.product, self.location, 10)
        self.quant = self.env["stock.quant"]._gather(self.product, self.location)

    def _inventory(self, name="INV/CANCEL"):
        inventory = self.env["stock.inventory"].create(
            {
                "name": name,
                "location_ids": [(6, 0, self.location.ids)],
                "product_ids": [(6, 0, self.product.ids)],
            }
        )
        inventory.action_start()
        return inventory

    def test_cancel_clears_pending_count(self):
        inventory = self._inventory()
        inventory.line_ids.product_qty = 12
        self.assertEqual(self.quant.inventory_quantity, 12)
        self.assertTrue(self.quant.inventory_quantity_set)

        inventory.action_cancel_draft()

        self.assertEqual(inventory.state, "draft")
        self.assertFalse(inventory.line_ids)
        self.assertFalse(self.quant.inventory_quantity_set)
        self.assertFalse(self.quant.inventory_quantity)
        self.assertFalse(self.quant.user_id)
        self.assertFalse(self.quant.inventory_id)
        self.assertFalse(self.quant.inventory_line_id)

    def test_cancel_finished_count_clears_pending_count(self):
        inventory = self._inventory()
        inventory.line_ids.product_qty = 12
        inventory.action_finish_count()

        inventory.action_cancel_draft()

        self.assertEqual(inventory.state, "draft")
        self.assertFalse(inventory.line_ids)
        self.assertFalse(self.quant.inventory_quantity_set)

    def test_apply_after_cancel_does_not_post_discarded_count(self):
        inventory = self._inventory()
        inventory.line_ids.product_qty = 12
        inventory.action_cancel_draft()

        # Ecranul standard aplica doar quant-urile cu numarare in asteptare (filtrul "To Apply")
        pending = self.env["stock.quant"].search(
            [("product_id", "=", self.product.id), ("inventory_quantity_set", "=", True)]
        )
        self.assertFalse(pending, "numararea anulata nu mai e in asteptare")
        pending.action_apply_inventory()

        self.assertEqual(self.quant.quantity, 10, "cantitatea anulata nu trebuie postata")
        self.assertFalse(
            self.env["stock.inventory"].search(
                [("id", "!=", inventory.id), ("line_ids.product_id", "=", self.product.id), ("state", "=", "done")]
            )
        )

    def test_cancel_keeps_count_of_other_inventory_in_progress(self):
        inventory = self._inventory("INV/CANCEL/A")
        other = self.env["stock.inventory"].create(
            {
                "name": "INV/CANCEL/B",
                "location_ids": [(6, 0, self.location.ids)],
                "product_ids": [(6, 0, self.product.ids)],
                "start_empty": True,
            }
        )
        other.action_start()
        line = self.env["stock.inventory.line"].create(
            {
                "inventory_id": other.id,
                "product_id": self.product.id,
                "location_id": self.location.id,
            }
        )
        line.product_qty = 15
        self.assertEqual(self.quant.inventory_quantity, 15)
        # și după terminarea numărării celuilalt inventar
        other.action_finish_count()

        inventory.action_cancel_draft()

        self.assertEqual(self.quant.inventory_quantity, 15, "numararea celuilalt inventar ramane")
        self.assertTrue(self.quant.inventory_quantity_set)
