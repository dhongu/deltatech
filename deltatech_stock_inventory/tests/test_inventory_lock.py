# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestInventoryLock(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids = [
            Command.link(cls.env.ref("stock.group_stock_manager").id),
            Command.link(cls.env.ref("deltatech_stock_inventory.group_view_inventory_button").id),
        ]
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.stock = cls.warehouse.lot_stock_id
        Location = cls.env["stock.location"]
        cls.zone = Location.create({"name": "Lock zone", "location_id": cls.stock.id})
        cls.shelf = Location.create({"name": "Lock shelf", "location_id": cls.zone.id})
        cls.other = Location.create({"name": "Free zone", "location_id": cls.stock.id})
        cls.supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.customer = cls.env.ref("stock.stock_location_customers")
        cls.product, cls.product_2 = cls.env["product.product"].create(
            [{"name": name, "type": "consu", "is_storable": True} for name in ("Lock product", "Lock product 2")]
        )
        for product in (cls.product, cls.product_2):
            for location in (cls.shelf, cls.other):
                cls.env["stock.quant"]._update_available_quantity(product, location, 10)

    def _move(self, source, dest, product=None, qty=1):
        product = product or self.product
        move = self.env["stock.move"].create(
            {
                "product_id": product.id,
                "product_uom": product.uom_id.id,
                "product_uom_qty": qty,
                "location_id": source.id,
                "location_dest_id": dest.id,
            }
        )
        move._action_confirm()
        move._action_assign()
        move.quantity = qty
        move.picked = True
        return move

    def _inventory(self, locations=None, lock=True, start=True, **vals):
        locations = self.zone if locations is None else locations
        inventory = self.env["stock.inventory"].create(
            {"name": "INV lock", "location_ids": [Command.set(locations.ids)], "lock_locations": lock, **vals}
        )
        if start:
            inventory.action_start()
        return inventory

    def test_default_off(self):
        inventory = self.env["stock.inventory"].create({"name": "INV", "location_ids": [Command.set(self.zone.ids)]})
        self.assertFalse(inventory.lock_locations)
        inventory.action_start()
        move = self._move(self.shelf, self.customer)
        move._action_done()
        self.assertEqual(move.state, "done")

    def test_in_and_out_refused_child_location(self):
        self._inventory()
        for source, dest in ((self.shelf, self.customer), (self.supplier, self.shelf), (self.other, self.zone)):
            with self.assertRaisesRegex(UserError, "INV lock"):
                self._move(source, dest)._action_done()
        # o locație din afara inventarului rămâne liberă
        move = self._move(self.other, self.customer)
        move._action_done()
        self.assertEqual(move.state, "done")

    def test_draft_does_not_lock(self):
        self._inventory(start=False)
        self._move(self.shelf, self.customer)._action_done()

    def test_existing_reservation_kept(self):
        move = self._move(self.shelf, self.customer, qty=4)
        inventory = self._inventory()
        self.assertEqual(move.state, "assigned")
        with self.assertRaises(UserError):
            move._action_done()
        self.assertEqual(inventory.line_ids.filtered(lambda li: li.product_id == self.product).theoretical_qty, 10)
        inventory.action_validate()
        move._action_done()
        self.assertEqual(move.state, "done")

    def test_validate_posts_own_moves_and_unlocks(self):
        inventory = self._inventory()
        inventory.line_ids.filtered(lambda li: li.product_id == self.product).product_qty = 7
        inventory.action_validate()
        self.assertEqual(inventory.move_ids.state, "done")
        self.assertEqual(self.env["stock.quant"]._get_available_quantity(self.product, self.shelf), 7)
        self._move(self.shelf, self.customer)._action_done()

    def test_own_moves_pass_while_in_progress(self):
        inventory = self._inventory()
        move = self._move(self.shelf, self.product.property_stock_inventory)
        move.inventory_id = inventory
        move._action_done()
        self.assertEqual(move.state, "done")

    def test_cancel_unlocks(self):
        inventory = self._inventory()
        inventory.action_cancel_draft()
        self._move(self.shelf, self.customer)._action_done()

    def test_other_inventory_and_quant_apply_refused(self):
        self._inventory()
        unlocked = self._inventory(self.shelf, lock=False, name="INV other")
        unlocked.line_ids[0].product_qty = 3
        with self.assertRaisesRegex(UserError, "INV lock"):
            unlocked.action_validate()
        quant = self.env["stock.quant"].search(
            [("product_id", "=", self.product_2.id), ("location_id", "=", self.shelf.id)]
        )
        quant.inventory_quantity = 2
        with self.assertRaisesRegex(UserError, "INV lock"):
            quant.action_apply_inventory()

    def test_overlapping_lock_refused(self):
        self._inventory()
        for locations in (self.shelf, self.stock):
            with self.assertRaisesRegex(UserError, "INV lock"):
                self._inventory(locations, name="INV second")
        self._inventory(self.other, name="INV free")

    def test_without_locations_locks_company(self):
        self._inventory(self.env["stock.location"])
        with self.assertRaises(UserError):
            self._move(self.other, self.customer)._action_done()
        # fără locație internă sau de tranzit nu există stoc de blocat
        self._move(self.supplier, self.customer)._action_done()

    def test_done_line_changes_refused(self):
        move = self._move(self.shelf, self.customer, qty=2)
        move._action_done()
        free_move = self._move(self.other, self.customer)
        free_move._action_done()
        self._inventory()
        with self.assertRaises(UserError):
            move.move_line_ids.quantity = 5
        with self.assertRaises(UserError):
            free_move.move_line_ids.location_id = self.shelf
        with self.assertRaises(UserError):
            move.move_line_ids.copy({"move_id": move.id, "quantity": 1})
        # o scriere care nu schimbă nimic nu mișcă stoc
        move.move_line_ids.write({"quantity": 2, "location_id": self.shelf.id})

    def test_not_storable_not_refused(self):
        self._inventory()
        product = self.env["product.product"].create({"name": "Lock consumable", "type": "consu"})
        self._move(self.shelf, self.customer, product=product)._action_done()

    def test_split_inventories_do_not_block_each_other(self):
        inventory = self._inventory()
        counted, not_counted = inventory.line_ids
        counted.write({"product_qty": 8, "is_ok": True})
        not_counted.is_ok = False
        inventory.action_new_for_not_ok()
        new_inventory = not_counted.inventory_id
        self.assertNotEqual(new_inventory, inventory)
        self.assertTrue(new_inventory.lock_locations)
        inventory.action_validate()
        with self.assertRaises(UserError):
            self._move(self.shelf, self.customer)._action_done()
        not_counted.product_qty = 6
        new_inventory.action_validate()
        self._move(self.shelf, self.customer)._action_done()

    def test_number_given_at_start(self):
        inventory = self._inventory(name="New")
        self.assertTrue(inventory.name.startswith("INV"))
        unlocked = self._inventory(self.other, lock=False, name="New")
        self.assertEqual(unlocked.name, "New")

    def test_applies_to_user_without_inventory_rights(self):
        self._inventory()
        user = new_test_user(self.env, "lock_no_stock", groups="base.group_user")
        locks = self.shelf.with_user(user)._get_locking_inventories()
        self.assertEqual(len(locks), 1)

    def test_check_is_done_once_per_batch(self):
        """The number of queries of the check does not depend on the number of lines."""
        self._inventory(self.other)

        def count(moves):
            lines = moves.move_line_ids
            self.env.flush_all()
            self.env.invalidate_all()
            before = self.env.cr.sql_log_count
            lines._check_inventory_lock()
            return self.env.cr.sql_log_count - before

        one = self._move(self.shelf, self.customer)
        many = self.env["stock.move"]
        for _index in range(8):
            many |= self._move(self.shelf, self.customer)
        count(one)  # umple cache-urile de registru, altfel prima măsurătoare iese mai mare
        self.assertEqual(count(many), count(one))
