# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestCapacityRules(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ir.config_parameter"].sudo().set_param("deltatech_auto_reorder_rule.dont_auto_create_rule", "True")
        cls.warehouse = cls.env["stock.warehouse"].create({"name": "Capacity WH", "code": "CAPW"})
        cls.stock = cls.warehouse.lot_stock_id
        cls.shelf_a, cls.shelf_b, cls.shelf_c = cls.env["stock.location"].create(
            [{"name": name, "location_id": cls.stock.id} for name in ("Shelf A", "Shelf B", "Shelf C")]
        )
        cls.product, cls.other = cls.env["product.product"].create(
            [{"name": name, "type": "consu", "is_storable": True} for name in ("Capacity P1", "Capacity P2")]
        )

    def _stock(self, product, location, quantity):
        self.env["stock.quant"]._update_available_quantity(product, location, quantity)

    def _category(self, capacities, allow="mixed"):
        return self.env["stock.storage.category"].create(
            {
                "name": "Capacity category",
                "allow_new_product": allow,
                "max_weight": 1000,
                "capacity_ids": [
                    Command.create({"product_id": product.id, "quantity": qty}) for product, qty in capacities.items()
                ],
            }
        )

    def _putaway(self, product, location):
        return self.env["stock.putaway.rule"].create(
            {"product_id": product.id, "location_in_id": self.stock.id, "location_out_id": location.id}
        )

    def _rule(self, product):
        return (
            self.env["stock.warehouse.orderpoint"]
            .with_context(active_test=False)
            .search([("product_id", "=", product.id), ("location_id", "=", self.stock.id)])
        )

    def _wizard(self, **values):
        action = self.warehouse.action_capacity_rules()
        return self.env[action["res_model"]].with_context(**action["context"]).create(values)

    def _apply(self, **values):
        wizard = self._wizard(**values)
        operations = {line.product_id: line.operation for line in wizard.line_ids}
        wizard.action_apply()
        return operations

    def assertRule(self, product, min_qty, max_qty, **values):
        self.assertRecordValues(
            self._rule(product),
            [{"product_min_qty": min_qty, "product_max_qty": max_qty, "capacity_rule": True, "active": True, **values}],
        )

    # ------------------------------------------------------------------ capacity
    def test_dedicated_shelves_are_summed(self):
        (self.shelf_a | self.shelf_b).max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._stock(self.product, self.shelf_b, 1)
        self.assertEqual(self._apply(), {self.product: "create"})
        self.assertRule(self.product, 20, 80, trigger="manual", warehouse_id=self.warehouse.id)
        self.assertEqual(self._rule(self.product).capacity_location_ids, self.shelf_a | self.shelf_b)

    def test_shared_shelf_without_product_capacity_is_ignored(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._stock(self.other, self.shelf_a, 5)
        self.assertFalse(self._apply())
        self.assertFalse(self._rule(self.product))

    def test_putaway_of_another_product_makes_the_shelf_shared(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._putaway(self.other, self.shelf_a)
        self.assertFalse(self._apply())

    def test_storage_category_capacity_on_a_shared_shelf(self):
        category = self._category({self.product: 30, self.other: 12})
        (self.shelf_a | self.shelf_b).storage_category_id = category
        self._stock(self.product, self.shelf_a, 5)
        self._stock(self.product, self.shelf_b, 5)
        self._stock(self.other, self.shelf_a, 5)
        self._apply(min_percent=50)
        self.assertRule(self.product, 30, 60)
        self.assertRule(self.other, 6, 12)

    def test_storage_category_is_limited_by_the_shelf(self):
        self.shelf_a.write({"storage_category_id": self._category({self.product: 100}).id, "max_products_leaf": 60})
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        self.assertRule(self.product, 15, 60)

    def test_category_without_capacity_for_the_product(self):
        self.shelf_a.write({"storage_category_id": self._category({self.other: 100}).id, "max_products_leaf": 60})
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        self.assertRule(self.product, 15, 60)

    def test_putaway_rule_without_stock(self):
        self.shelf_a.max_products_leaf = 40
        self._putaway(self.product, self.shelf_a)
        self._apply()
        self.assertRule(self.product, 10, 40)

    def test_locations_outside_the_stock_are_ignored(self):
        other_warehouse = self.env["stock.warehouse"].create({"name": "Capacity W2", "code": "CAP2"})
        shelf = self.env["stock.location"].create(
            {"name": "Shelf", "location_id": other_warehouse.lot_stock_id.id, "max_products_leaf": 40}
        )
        self._stock(self.product, shelf, 5)
        self.assertFalse(self._apply())

    def test_minimum_is_rounded_up(self):
        self.shelf_a.max_products_leaf = 7
        self._stock(self.product, self.shelf_a, 5)
        self.env["decimal.precision"].search([("name", "=", "Product Unit")]).digits = 0
        self._apply(min_percent=30)
        self.assertRule(self.product, 3, 7)

    # ------------------------------------------------------------------ next runs
    def test_empty_shelf_still_belongs_to_the_product(self):
        """A product out of stock keeps its rule: this is when it has to be ordered."""
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        self._stock(self.product, self.shelf_a, -5)
        self.assertEqual(self._apply(), {self.product: "unchanged"})
        self.assertRule(self.product, 10, 40)

    def test_shelf_given_to_another_product(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        self._stock(self.product, self.shelf_a, -5)
        self._stock(self.other, self.shelf_a, 5)
        self.assertEqual(self._apply(), {self.other: "create", self.product: "archive"})
        self.assertFalse(self._rule(self.product).active)
        self.assertRule(self.other, 10, 40)

    def test_update_archive_and_restore(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        rule = self._rule(self.product)
        self.shelf_a.max_products_leaf = 80
        self.assertEqual(self._apply(), {self.product: "update"})
        self.assertRule(self.product, 20, 80)
        self.shelf_a.max_products_leaf = 0
        self.assertEqual(self._apply(), {self.product: "archive"})
        self.assertFalse(rule.active)
        self.assertFalse(self._apply(), "an archived rule without capacity is left alone")
        self.shelf_a.max_products_leaf = 60
        self.assertEqual(self._apply(), {self.product: "restore"})
        self.assertRule(self.product, 15, 60)
        self.assertEqual(self._rule(self.product), rule)

    def test_new_shelf_with_the_same_total(self):
        """The remembered shelves are refreshed also when the quantities do not change."""
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        (self.shelf_a | self.shelf_b).max_products_leaf = 20
        self._stock(self.product, self.shelf_b, 5)
        wizard = self._wizard()
        self.assertEqual(wizard.line_ids.operation, "shelves")
        self.assertTrue(wizard.has_changes, "the Apply button must be available")
        wizard.action_apply()
        self.assertRule(self.product, 10, 40)
        self.assertEqual(self._rule(self.product).capacity_location_ids, self.shelf_a | self.shelf_b)
        self.assertFalse(self._wizard().has_changes)

    def test_products_that_swap_their_shelves(self):
        """After a swap, a product out of stock keeps its rule and the other one does not get its shelf."""
        (self.shelf_a | self.shelf_b).max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._stock(self.other, self.shelf_b, 5)
        self._apply()
        self._stock(self.product, self.shelf_a, -5)
        self._stock(self.other, self.shelf_b, -5)
        self._stock(self.product, self.shelf_b, 5)
        self._stock(self.other, self.shelf_a, 5)
        self.assertEqual(self._apply(), {self.product: "shelves", self.other: "shelves"})
        self.assertEqual(self._rule(self.product).capacity_location_ids, self.shelf_b)
        self.assertEqual(self._rule(self.other).capacity_location_ids, self.shelf_a)
        self._stock(self.product, self.shelf_b, -5)
        self.assertEqual(self._apply(), {self.product: "unchanged", self.other: "unchanged"})
        self.assertRule(self.product, 10, 40)
        self.assertRule(self.other, 10, 40)

    # ------------------------------------------------------------------ existing rules
    def _existing_rule(self, min_qty, max_qty, **values):
        return self.env["stock.warehouse.orderpoint"].create(
            {
                "product_id": self.product.id,
                "location_id": self.stock.id,
                "product_min_qty": min_qty,
                "product_max_qty": max_qty,
                **values,
            }
        )

    def test_manual_rule_is_not_touched(self):
        rule = self._existing_rule(3, 9)
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self.assertEqual(self._apply(), {self.product: "manual"})
        self.assertRecordValues(rule, [{"product_min_qty": 3, "product_max_qty": 9, "capacity_rule": False}])
        # an archived one neither: it is not created again
        rule.active = False
        self.assertEqual(self._apply(), {self.product: "manual"})
        self.assertFalse(rule.active)
        self.assertEqual(self._rule(self.product), rule)

    def test_empty_rule_of_a_new_product_is_taken_over(self):
        self.product.create_rule()
        rule = self._rule(self.product)
        self.assertEqual(len(rule), 1)
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self.assertEqual(self._apply(take_over=False), {self.product: "manual"})
        self.assertFalse(rule.capacity_rule)
        self.assertEqual(self._apply(), {self.product: "take_over"})
        self.assertRule(self.product, 10, 40)
        # without capacity it goes back to what it was
        self.shelf_a.max_products_leaf = 0
        self.assertEqual(self._apply(), {self.product: "reset"})
        self.assertRecordValues(
            rule,
            [
                {
                    "active": True,
                    "product_min_qty": 0,
                    "product_max_qty": 0,
                    "capacity_rule": False,
                    "capacity_taken_over": False,
                    "capacity_location_ids": [],
                }
            ],
        )

    def test_unticked_rule_is_kept(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        self._rule(self.product).write({"capacity_rule": False, "product_min_qty": 1})
        self.assertEqual(self._apply(), {self.product: "manual"})
        self.assertEqual(self._rule(self.product).product_min_qty, 1)

    # ------------------------------------------------------------------ wizard
    def test_preview_changes_nothing_and_follows_the_percent(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        action = self.warehouse.action_capacity_rules()
        form = Form(self.env[action["res_model"]].with_context(**action["context"]))
        self.assertEqual(form.min_percent, 25)
        line = form.line_ids._records[0]
        self.assertEqual((line["min_qty"], line["max_qty"]), (10, 40))
        form.min_percent = 50
        line = form.line_ids._records[0]
        self.assertEqual((line["min_qty"], line["max_qty"]), (20, 40))
        wizard = form.save()
        self.assertTrue(wizard.has_changes)
        self.assertFalse(self._rule(self.product))
        result = wizard.action_apply()
        self.assertEqual(self.env[result["res_model"]].search(result["domain"]), self._rule(self.product))
        self.assertEqual(self.warehouse.capacity_min_percent, 50)
        self.assertFalse(self._wizard().has_changes)

    def test_percent_limits(self):
        with self.assertRaises(ValidationError):
            self._wizard(min_percent=101)

    def test_access(self):
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        manager = new_test_user(self.env, "capacity_manager", groups="stock.group_stock_manager")
        user = new_test_user(self.env, "capacity_user", groups="stock.group_stock_user")
        Wizard = self.env["stock.capacity.rule.wizard"]
        with self.assertRaises(AccessError):
            Wizard.with_user(user).create({"warehouse_id": self.warehouse.id})
        Wizard.with_user(manager).create({"warehouse_id": self.warehouse.id}).action_apply()
        self.assertRule(self.product, 10, 40)

    def test_auto_trigger_and_route_like_the_other_rules(self):
        self.env["ir.config_parameter"].sudo().set_param(
            "deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules", "True"
        )
        route = self.env.ref("purchase_stock.route_warehouse0_buy")
        self.env["stock.route"].search([("use_this_for_auto_rules", "=", True)]).use_this_for_auto_rules = False
        route.use_this_for_auto_rules = True
        self.shelf_a.max_products_leaf = 40
        self._stock(self.product, self.shelf_a, 5)
        self._apply()
        self.assertRule(self.product, 10, 40, trigger="auto", route_id=route.id)
