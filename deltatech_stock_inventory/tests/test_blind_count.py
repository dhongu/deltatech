# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

REPORT_POSITION = "deltatech_stock_inventory.report_inventory_position"
REPORT_DIFF = "deltatech_stock_inventory.report_inventory_diff"


@tagged("post_install", "-at_install")
class TestBlindCount(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = "stock.group_stock_user,stock.group_stock_multi_locations"
        cls.counter = new_test_user(cls.env, "blind_counter", groups=groups)
        cls.manager = new_test_user(
            cls.env,
            "blind_manager",
            groups="stock.group_stock_manager,stock.group_stock_multi_locations,"
            "deltatech_stock_inventory.group_view_inventory_button",
        )
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.zone = cls.env["stock.location"].create({"name": "Blind zone", "location_id": warehouse.lot_stock_id.id})
        cls.customer = cls.env.ref("stock.stock_location_customers")
        cls.product, cls.product_2, cls.product_3 = cls.env["product.product"].create(
            [{"name": f"Blind product {i}", "type": "consu", "is_storable": True} for i in range(3)]
        )
        for product, qty in ((cls.product, 1234), (cls.product_2, 10)):
            cls.env["stock.quant"]._update_available_quantity(product, cls.zone, qty)

    def _inventory(self, blind=True, **vals):
        inventory = (
            self.env["stock.inventory"]
            .with_user(self.counter)
            .create({"name": "INV blind", "location_ids": [Command.set(self.zone.ids)], "blind_count": blind, **vals})
        )
        inventory.action_start()
        return inventory

    def _line(self, inventory, product=None):
        return inventory.line_ids.filtered(lambda line: line.product_id == (product or self.product))

    def _count(self, inventory, qty=1200):
        self._line(inventory).write({"product_qty": qty, "is_ok": True})
        self._line(inventory, self.product_2).write({"product_qty": 10, "is_ok": True})

    def _html(self, report, inventory):
        return self.env["ir.actions.report"].with_user(inventory.env.user)._render_qweb_html(report, inventory.ids)[0]

    def test_default_off(self):
        """Without the option nothing changes: prefilled quantities, visible stock, direct validation."""
        inventory = self._inventory(blind=False)
        self.assertFalse(inventory.hide_theoretical)
        self.assertEqual(self._line(inventory).product_qty, 1234)
        self.assertFalse(inventory.action_open_inventory_lines()["context"]["hide_theoretical"])
        self.assertIn(b"1,234", self._html(REPORT_POSITION, inventory))
        inventory.with_user(self.manager).action_validate()
        self.assertEqual(inventory.state, "done")

    def test_hidden_from_the_counter_only(self):
        inventory = self._inventory()
        line = self._line(inventory)
        self.assertEqual(line.product_qty, 0)
        self.assertEqual(line.theoretical_qty, 1234)
        self.assertTrue(inventory.hide_theoretical)
        self.assertTrue(line.hide_theoretical)
        self.assertTrue(inventory.action_open_inventory_lines()["context"]["hide_theoretical"])
        self.assertFalse(inventory.with_user(self.manager).hide_theoretical)
        self.assertFalse(line.with_user(self.manager).hide_theoretical)

        self._count(inventory)
        inventory.action_finish_count()
        self.assertFalse(inventory.hide_theoretical)
        self.assertFalse(line.hide_theoretical)

    def test_line_form(self):
        """The cells of the on hand quantity and of the difference are invisible in the list of lines."""
        inventory = self._inventory()
        view = "deltatech_stock_inventory.view_inventory_form"
        for user, invisible in ((self.counter, True), (self.manager, False)):
            with Form(inventory.with_user(user), view=view) as form, form.line_ids.edit(0) as line:
                for name in ("theoretical_qty", "difference_qty"):
                    self.assertEqual(bool(line._get_modifier(name, "invisible")), invisible, name)

    def test_new_line_does_not_reveal_the_stock(self):
        self.env["stock.quant"]._update_available_quantity(self.product_3, self.zone, 77)
        for blind, expected in ((True, 0), (False, 77)):
            inventory = self.env["stock.inventory"].create(
                {"name": "INV", "location_ids": [Command.set(self.zone.ids)], "blind_count": blind, "state": "confirm"}
            )
            line = self.env["stock.inventory.line"].new(
                {"inventory_id": inventory.id, "product_id": self.product_3.id, "location_id": self.zone.id}
            )
            line._onchange_quantity_context()
            self.assertEqual(line.theoretical_qty, 77)
            self.assertEqual(line.product_qty, expected)

    def test_search_difference_refused(self):
        inventory = self._inventory()
        Line = self.env["stock.inventory.line"].with_context(default_inventory_id=inventory.id)
        with self.assertRaisesRegex(UserError, "hidden"):
            Line.with_user(self.counter).search([("difference_qty", "!=", 0)])
        self.assertEqual(len(Line.with_user(self.manager).search([("difference_qty", "!=", 0)])), 2)

    def test_reports(self):
        inventory = self._inventory()
        # foaia de numărare o tipărește și managerul: rămâne fără stoc scriptic
        for user in (self.counter, self.manager):
            html = self._html(REPORT_POSITION, inventory.with_user(user))
            self.assertIn(b"Blind product 0", html)
            self.assertNotIn(b"1,234", html)
            self.assertNotIn(b"Theoretical Quantity", html)
            self.assertNotIn(b"Total general", html)
        self.assertNotIn(b"Blind product 0", self._html(REPORT_DIFF, inventory))
        self.assertIn(b"1,234", self._html(REPORT_DIFF, inventory.with_user(self.manager)))
        self._count(inventory)
        inventory.action_finish_count()
        self.assertIn(b"1,234", self._html(REPORT_POSITION, inventory))
        self.assertIn(b"Blind product 0", self._html(REPORT_DIFF, inventory))

    def test_blind_needs_the_count_finished(self):
        inventory = self._inventory()
        with self.assertRaisesRegex(UserError, "Finish the count"):
            inventory.with_user(self.manager).action_validate()
        # o linie nenumărată ar scoate tot stocul
        with self.assertRaisesRegex(UserError, "2 lines are not counted yet"):
            inventory.action_finish_count()
        self._count(inventory)
        inventory.action_finish_count()
        self.assertEqual(inventory.state, "counted")
        inventory.with_user(self.manager).action_validate()
        self.assertEqual(inventory.state, "done")
        self.assertEqual(self.product.with_context(location=self.zone.id).qty_available, 1200)
        self.assertEqual(self.product_2.with_context(location=self.zone.id).qty_available, 10)

    def test_quantities_frozen_after_the_count(self):
        inventory = self._inventory(blind=False)
        line = self._line(inventory)
        inventory.action_finish_count()
        self.assertFalse(line.is_editable)
        with self.assertRaisesRegex(UserError, "is finished"):
            line.product_qty = 5
        with self.assertRaisesRegex(UserError, "is finished"):
            line.action_reset_product_qty()
        with self.assertRaisesRegex(UserError, "is finished"):
            self.env["stock.inventory.line"].create(
                {"inventory_id": inventory.id, "product_id": self.product_3.id, "location_id": self.zone.id}
            )
        with self.assertRaisesRegex(UserError, "not in progress"):
            inventory.action_finish_count()

        with self.assertRaisesRegex(UserError, "administrator"):
            inventory.action_resume_count()
        inventory.with_user(self.manager).action_resume_count()
        self.assertEqual(inventory.state, "confirm")
        line.product_qty = 5
        with self.assertRaisesRegex(UserError, "not finished"):
            inventory.with_user(self.manager).action_resume_count()

    def test_lines_frozen_after_the_count(self):
        """The server refuses to delete, move or re-identify a line, not only to change its quantity."""
        inventory = self._inventory(blind=False)
        other = self._inventory(blind=False)
        line = self._line(inventory)
        line.is_ok = False
        other_line = self._line(other)
        inventory.action_finish_count()
        for vals in (
            {"is_ok": True},
            {"prod_lot_id": False},
            {"location_id": self.zone.location_id.id},
            {"product_id": self.product_3.id},
            {"standard_price": 5},
            {"inventory_id": other.id},
        ):
            with self.subTest(vals=vals), self.assertRaisesRegex(UserError, "is finished"):
                line.write(vals)
        with self.assertRaisesRegex(UserError, "is finished"):
            other_line.write({"inventory_id": inventory.id})
        with self.assertRaisesRegex(UserError, "is finished"):
            # doar administratorul are drept de ștergere pe linii
            line.with_user(self.manager).unlink()
        with self.assertRaisesRegex(UserError, "is finished"):
            inventory.with_user(self.manager).action_remove_not_ok()
        with self.assertRaisesRegex(UserError, "is finished"):
            inventory.action_new_for_not_ok()
        # stocul scriptic se poate reciti și după terminarea numărării
        line.action_refresh_quantity()

        inventory.with_user(self.manager).action_resume_count()
        line.is_ok = True
        line.with_user(self.manager).unlink()
        self.assertEqual(inventory.line_ids.product_id, self.product_2)

    def test_lock_kept_until_validation(self):
        inventory = self._inventory(blind=False, lock_locations=True)
        inventory.action_finish_count()
        move = self.env["stock.move"].create(
            {
                "product_id": self.product.id,
                "product_uom": self.product.uom_id.id,
                "product_uom_qty": 1,
                "location_id": self.zone.id,
                "location_dest_id": self.customer.id,
            }
        )
        move._action_confirm()
        move._action_assign()
        move.quantity = 1
        move.picked = True
        with self.assertRaises(UserError):
            move._action_done()
        inventory.with_user(self.manager).action_validate()
        move._action_done()
        self.assertEqual(move.state, "done")

    def test_cancel_finished_count(self):
        inventory = self._inventory(blind=False)
        inventory.action_finish_count()
        inventory.with_user(self.manager).action_cancel_draft()
        self.assertEqual(inventory.state, "draft")
        self.assertFalse(inventory.line_ids)

    def test_split_not_ok_stays_blind(self):
        inventory = self._inventory()
        self._line(inventory).write({"product_qty": 1200, "is_ok": True})
        inventory.action_new_for_not_ok()
        inventory.action_finish_count()
        other = self.env["stock.inventory"].search([("split_inventory_id", "=", inventory.id)])
        self.assertTrue(other.blind_count)
        self.assertEqual(other.state, "confirm")
        self.assertEqual(other.line_ids.product_id, self.product_2)
