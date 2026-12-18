# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

USE_AUTO = "deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules"
DONT_CREATE = "deltatech_auto_reorder_rule.dont_auto_create_rule"


@tagged("post_install", "-at_install")
class TestAutoRuleTrigger(TransactionCase):
    """The trigger of the generated rules follows ``use_auto_instead_of_manual_rules``."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.params = cls.env["ir.config_parameter"].sudo()
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.orderpoint_model = cls.env["stock.warehouse.orderpoint"].with_context(active_test=False)
        cls.vendor = cls.env["res.partner"].create({"name": "Auto trigger vendor"})
        cls.customer = cls.env["res.partner"].create({"name": "Auto trigger customer"})
        cls.buy_route = cls.env.ref("purchase_stock.route_warehouse0_buy")
        # only the warehouse of the test generates rules, whatever the database holds
        cls.env["stock.warehouse"].search([("id", "!=", cls.warehouse.id)]).generate_reorder_rules = False
        cls.warehouse.generate_reorder_rules = True

    def _set(self, key, value):
        if value is None:
            self.params.search([("key", "=", key)]).unlink()
        else:
            self.params.set_str(key, value)

    def _product(self, name="Auto trigger product", **vals):
        return self.env["product.product"].create({"name": name, "type": "consu", "is_storable": True, **vals})

    def _rules(self, product):
        return self.orderpoint_model.search([("product_id", "=", product.id)])

    # ------------------------------------------------------------------ parameter

    def test_default_is_manual(self):
        """Without the parameter the rules stay manual, as before."""
        self._set(USE_AUTO, None)
        rule = self._rules(self._product())
        self.assertEqual(len(rule), 1)
        self.assertEqual(rule.trigger, "manual")

    def test_parameter_values(self):
        """Only an enabled value switches the rules to automatic; 'False' must not."""
        cases = [
            ("True", "auto"),
            ("true", "auto"),
            ("1", "auto"),
            ("yes", "auto"),
            ("False", "manual"),
            ("false", "manual"),
            ("0", "manual"),
            ("no", "manual"),
            ("", "manual"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self._set(USE_AUTO, value)
                rule = self._rules(self._product(f"Auto trigger {value!r}"))
                self.assertEqual(len(rule), 1)
                self.assertEqual(rule.trigger, expected)

    def test_rule_values_on_auto(self):
        """An automatic rule keeps the other values of the generated rule: Min/Max 0, route, stock location."""
        self._set(USE_AUTO, "True")
        self.buy_route.use_this_for_auto_rules = True
        rule = self._rules(self._product())
        self.assertRecordValues(
            rule,
            [
                {
                    "trigger": "auto",
                    "product_min_qty": 0.0,
                    "product_max_qty": 0.0,
                    "route_id": self.buy_route.id,
                    "location_id": self.warehouse.lot_stock_id.id,
                    "company_id": self.company.id,
                }
            ],
        )

    def test_create_rule_action_uses_parameter(self):
        """The Create rule action on existing products follows the parameter too."""
        self._set(DONT_CREATE, "True")
        self._set(USE_AUTO, "True")
        product = self._product()
        self.assertFalse(self._rules(product))
        product.create_rule()
        self.assertEqual(self._rules(product).trigger, "auto")

    def test_dont_auto_create_still_wins(self):
        """The automatic trigger does not bring back the rules disabled by dont_auto_create_rule."""
        self._set(DONT_CREATE, "True")
        self._set(USE_AUTO, "True")
        self.assertFalse(self._rules(self._product()))

    def test_every_warehouse_gets_the_trigger(self):
        self._set(USE_AUTO, "True")
        warehouse_2 = self.env["stock.warehouse"].create(
            {"name": "Auto trigger W2", "code": "ATW2", "company_id": self.company.id}
        )
        rules = self._rules(self._product())
        self.assertEqual(rules.location_id, self.warehouse.lot_stock_id | warehouse_2.lot_stock_id)
        self.assertEqual(set(rules.mapped("trigger")), {"auto"})

    def test_existing_rules_are_not_changed(self):
        """Switching the parameter on does not rewrite the rules that already exist and adds no duplicate."""
        self._set(USE_AUTO, "False")
        product = self._product()
        manual_rule = self._rules(product)
        self.assertEqual(manual_rule.trigger, "manual")
        self._set(USE_AUTO, "True")
        warehouse_2 = self.env["stock.warehouse"].create(
            {"name": "Auto trigger W3", "code": "ATW3", "company_id": self.company.id}
        )
        product.create_rule()
        rules = self._rules(product)
        self.assertEqual(len(rules), 2)
        self.assertEqual(manual_rule.trigger, "manual")
        new_rule = rules - manual_rule
        self.assertEqual(new_rule.location_id, warehouse_2.lot_stock_id)
        self.assertEqual(new_rule.trigger, "auto")

    def test_wizard_keeps_its_own_trigger(self):
        """The Rules Wizard uses the trigger chosen in the wizard, not the parameter."""
        self._set(USE_AUTO, "True")
        self._set(DONT_CREATE, "True")
        product = self._product()
        wizard = (
            self.env["order.rules.details.wizard"]
            .with_context(active_id=product.product_tmpl_id.id)
            .create(
                {
                    "min_quantity": 1,
                    "max_quantity": 5,
                    "trigger": "manual",
                    "stock_location_ids": [Command.set(self.warehouse.lot_stock_id.ids)],
                }
            )
        )
        wizard.do_create()
        self.assertEqual(self._rules(product).trigger, "manual")

    # ------------------------------------------------------------------ replenishment

    def _sold_product(self, use_auto):
        """A new bought product without stock and a confirmed delivery of 1 unit: what the shop does."""
        self._set(USE_AUTO, use_auto)
        # in 20.0 Buy is only a warehouse route: product.template.route_ids accepts product-selectable routes only
        self.buy_route.product_selectable = True
        product = self._product(
            route_ids=[Command.link(self.buy_route.id)],
            seller_ids=[Command.create({"partner_id": self.vendor.id, "min_qty": 1.0, "price": 10.0})],
        )
        picking_type = self.warehouse.out_type_id
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": picking_type.id,
                "partner_id": self.customer.id,
                "location_id": self.warehouse.lot_stock_id.id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_qty": 1.0,
                            "location_id": self.warehouse.lot_stock_id.id,
                            "location_dest_id": self.env.ref("stock.stock_location_customers").id,
                        }
                    )
                ],
            }
        )
        picking.action_confirm()
        self.assertEqual(product.virtual_available, -1.0)
        return product

    def _purchase_lines(self, product):
        return self.env["purchase.order.line"].search([("product_id", "=", product.id)])

    def test_scheduler_orders_automatic_rule(self):
        """With the parameter on, the scheduler puts the sold product in a request for quotation."""
        product = self._sold_product("True")
        self.assertEqual(self._rules(product).trigger, "auto")
        self.env["stock.rule"].run_scheduler(company_id=self.company.id)
        lines = self._purchase_lines(product)
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines.product_qty, 1.0)
        self.assertEqual(lines.order_id.partner_id, self.vendor)

    def test_scheduler_skips_manual_rule(self):
        """With the parameter off the rule stays manual: the scheduler does not order it."""
        product = self._sold_product("False")
        rule = self._rules(product)
        self.assertEqual(rule.trigger, "manual")
        self.env["stock.rule"].run_scheduler(company_id=self.company.id)
        self.assertFalse(self._purchase_lines(product))
        # it is only waiting in Replenishment, to be ordered by hand
        rule._compute_qty_to_order_computed()
        self.assertEqual(rule.qty_to_order, 1.0)
