# ©  2015-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com>
# See README.rst file on addons root folder for license details

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestInventoryResetDone(TransactionCase):
    """Issue #4114: a validated inventory must not be reset to draft (and then deleted)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.location = cls.env["stock.location"].create({"name": "Reset Loc", "usage": "internal"})
        cls.product = cls.env["product.product"].create({"name": "Reset product", "is_storable": True})
        cls.manager = new_test_user(
            cls.env,
            login="inv_reset_manager",
            groups="stock.group_stock_manager,stock.group_stock_multi_locations",
        )

    def _inventory(self, env):
        inventory = env["stock.inventory"].create(
            {
                "name": "INV/RESET",
                "location_ids": [(6, 0, self.location.ids)],
                "product_ids": [(6, 0, self.product.ids)],
            }
        )
        inventory.action_start()
        return inventory

    def test_reset_done_inventory_is_rejected(self):
        env = self.env(user=self.manager)
        inventory = self._inventory(env)
        env["stock.inventory.line"].create(
            {
                "inventory_id": inventory.id,
                "product_id": self.product.id,
                "location_id": self.location.id,
                "product_qty": 5.0,
            }
        )
        inventory.action_validate()
        self.assertEqual(inventory.state, "done")
        lines = inventory.line_ids
        self.assertTrue(lines)

        with self.assertRaises(UserError):
            inventory.action_cancel_draft()

        self.assertEqual(inventory.state, "done")
        self.assertTrue(lines.exists())
        with self.assertRaises(UserError):
            inventory.unlink()
        self.assertTrue(inventory.exists())
        self.assertEqual(self.product.with_context(location=self.location.id).qty_available, 5.0)

    def test_cancel_confirmed_inventory_still_works(self):
        env = self.env(user=self.manager)
        inventory = self._inventory(env)
        self.assertEqual(inventory.state, "confirm")

        inventory.action_cancel_draft()

        self.assertEqual(inventory.state, "draft")
        self.assertFalse(inventory.line_ids)
