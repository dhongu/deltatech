# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestInventoryMergeCompany(TransactionCase):
    """#4134: the merge wizard must not mix inventories from different companies."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "MERGE-4134 company B"})
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=(cls.company_a | cls.company_b).ids))
        # shared products: deltatech_product_category defaults company_id to the current company
        cls.product = cls.env["product.product"].create(
            {"name": "MERGE-4134", "is_storable": True, "company_id": False}
        )
        cls.product_2 = cls.env["product.product"].create(
            {"name": "MERGE-4134 bis", "is_storable": True, "company_id": False}
        )
        cls.location_a = (
            cls.env["stock.warehouse"].search([("company_id", "=", cls.company_a.id)], limit=1).lot_stock_id
        )
        cls.location_b = (
            cls.env["stock.warehouse"].search([("company_id", "=", cls.company_b.id)], limit=1).lot_stock_id
        )

    def _done_inventory(self, company, location, name, product=None):
        product = product or self.product
        inventory = self.env["stock.inventory"].create(
            {"name": name, "company_id": company.id, "location_ids": [Command.set(location.ids)]}
        )
        self.env["stock.inventory.line"].create(
            {
                "inventory_id": inventory.id,
                "product_id": product.id,
                "product_uom_id": product.uom_id.id,
                "location_id": location.id,
                "product_qty": 5.0,
            }
        )
        inventory.state = "done"
        return inventory

    def _wizard(self, inventories, company, location):
        return (
            self.env["stock.inventory.merge"]
            .with_context(active_model="stock.inventory", active_ids=inventories.ids)
            .create({"name": "MERGED-4134", "company_id": company.id, "location_id": location.id})
        )

    def test_merge_rejects_mixed_companies(self):
        inv_a = self._done_inventory(self.company_a, self.location_a, "4134 A")
        inv_b = self._done_inventory(self.company_b, self.location_b, "4134 B")
        inventories = inv_a | inv_b
        wizard = self._wizard(inventories, self.company_a, self.location_a)
        with self.assertRaises(UserError):
            wizard.merge_inventory()
        self.assertEqual(inventories.exists(), inventories, "Source inventories must not be deleted")
        self.assertEqual(inv_b.line_ids.company_id, self.company_b)
        self.assertFalse(self.env["stock.inventory"].search([("name", "=", "MERGED-4134")]))

    def test_merge_rejects_wizard_company_mismatch(self):
        inventories = self._done_inventory(self.company_b, self.location_b, "4134 B1") | self._done_inventory(
            self.company_b, self.location_b, "4134 B2"
        )
        wizard = self._wizard(inventories, self.company_a, self.location_a)
        with self.assertRaises(UserError):
            wizard.merge_inventory()
        self.assertEqual(inventories.exists(), inventories)

    def test_merge_rejects_location_of_other_company(self):
        inventories = self._done_inventory(self.company_b, self.location_b, "4134 B1") | self._done_inventory(
            self.company_b, self.location_b, "4134 B2"
        )
        wizard = self._wizard(inventories, self.company_b, self.location_a)
        with self.assertRaises(UserError):
            wizard.merge_inventory()
        self.assertEqual(inventories.exists(), inventories)

    def test_default_company_from_selection(self):
        inventories = self._done_inventory(self.company_b, self.location_b, "4134 B1") | self._done_inventory(
            self.company_b, self.location_b, "4134 B2"
        )
        defaults = (
            self.env["stock.inventory.merge"]
            .with_context(active_model="stock.inventory", active_ids=inventories.ids)
            .default_get(["company_id", "location_id", "name"])
        )
        self.assertEqual(defaults["company_id"], self.company_b.id)
        self.assertEqual(defaults["location_id"], self.location_b.id)

    def test_merge_same_company(self):
        inventories = self._done_inventory(self.company_b, self.location_b, "4134 B1") | self._done_inventory(
            self.company_b, self.location_b, "4134 B2", self.product_2
        )
        action = self._wizard(inventories, self.company_b, self.location_b).merge_inventory()
        merged = self.env["stock.inventory"].browse(action["res_id"])
        self.assertEqual(merged.company_id, self.company_b)
        self.assertEqual(len(merged.line_ids), 2)
        self.assertEqual(merged.line_ids.company_id, self.company_b)
        self.assertFalse(inventories.exists())
