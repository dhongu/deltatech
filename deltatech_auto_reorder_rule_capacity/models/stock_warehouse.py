# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from collections import defaultdict

from odoo import Command, fields, models


class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    capacity_min_percent = fields.Float(
        string="Minimum from Capacity (%)",
        default=25.0,
        help="Minimum of the rules made from capacity, as a percentage of their maximum.",
    )

    _check_capacity_min_percent = models.Constraint(
        "CHECK(capacity_min_percent >= 0 AND capacity_min_percent <= 100)",
        "The minimum from capacity must be between 0 and 100%.",
    )

    def action_capacity_rules(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Rules from Capacity"),
            "res_model": "stock.capacity.rule.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_warehouse_id": self.id},
        }

    def _get_capacity_rules(self):
        """All the rules on the stock location of the warehouse, archived ones included: there can be
        only one for each product."""
        self.ensure_one()
        return (
            self.env["stock.warehouse.orderpoint"]
            .with_context(active_test=False)
            .search([("location_id", "=", self.lot_stock_id.id), ("company_id", "=", self.company_id.id)])
        )

    def _get_product_capacities(self, rules):
        """Capacity of the shelves of each product: {product: (quantity, locations)}.

        A shelf belongs to the products in stock on it and to those sent to it by a putaway rule, then,
        when it is empty, to the product it was counted for the last time.
        """
        self.ensure_one()
        locations = self.env["stock.location"].search(
            [("id", "child_of", self.lot_stock_id.id), ("usage", "=", "internal"), ("child_ids", "=", False)]
        )
        products_by_location = defaultdict(set)
        for location, product in self.env["stock.quant"]._read_group(
            [("location_id", "in", locations.ids), ("quantity", ">", 0)], ["location_id", "product_id"]
        ):
            products_by_location[location].add(product.id)
        for putaway in self.env["stock.putaway.rule"].search(
            [("location_out_id", "in", locations.ids), ("product_id", "!=", False)]
        ):
            products_by_location[putaway.location_out_id].add(putaway.product_id.id)
        previous_by_location = defaultdict(set)
        for rule in rules.filtered("capacity_rule"):
            for location in rule.capacity_location_ids & locations:
                previous_by_location[location].add(rule.product_id.id)

        category_capacities = {
            category: {capacity.product_id.id: capacity.quantity for capacity in category.product_capacity_ids}
            for category in locations.storage_category_id
        }

        capacities = {}
        for location in locations:
            category = location.storage_category_id
            category_capacity = category_capacities.get(category, {})
            current = products_by_location[location]
            previous = previous_by_location[location]
            if current and category.allow_new_product != "mixed":
                previous = set()
            limit = location.max_products_leaf
            for product_id in current | previous:
                quantity = category_capacity.get(product_id, 0.0)
                if quantity and limit:
                    quantity = min(quantity, limit)
                elif not quantity and (current or previous) == {product_id}:
                    # the limit is for all the products together: it is the capacity of a product
                    # only on a shelf dedicated to it
                    quantity = limit
                if quantity > 0:
                    total, product_locations = capacities.get(product_id, (0.0, self.env["stock.location"]))
                    capacities[product_id] = (total + quantity, product_locations | location)
        products = self.env["product.product"].browse(capacities).filtered(lambda p: p.active and p.is_storable)
        return {product: capacities[product.id] for product in products}

    def _get_capacity_plan(self, min_percent, take_over):
        """What the action does for each product: a list of dicts, without changing anything."""
        self.ensure_one()
        rules = self._get_capacity_rules()
        rule_by_product = {rule.product_id: rule for rule in rules}
        plan = []
        capacities = self._get_product_capacities(rules)
        for product, (quantity, locations) in capacities.items():
            uom = product.uom_id
            max_qty = uom.round(quantity, rounding_method="DOWN")
            min_qty = min(uom.round(max_qty * min_percent / 100.0, rounding_method="UP"), max_qty)
            rule = rule_by_product.get(product, rules.browse())
            if not rule:
                operation = "create"
            elif not rule.capacity_rule:
                is_empty = uom.is_zero(rule.product_min_qty) and uom.is_zero(rule.product_max_qty)
                operation = "take_over" if take_over and rule.active and is_empty else "manual"
            elif not rule.active:
                operation = "restore"
            elif uom.compare(rule.product_min_qty, min_qty) or uom.compare(rule.product_max_qty, max_qty):
                operation = "update"
            elif rule.capacity_location_ids != locations:
                # the remembered shelves decide who owns an empty shelf: they must follow the product
                operation = "shelves"
            else:
                operation = "unchanged"
            plan.append(
                {
                    "product": product,
                    "rule": rule,
                    "operation": operation,
                    "min_qty": min_qty,
                    "max_qty": max_qty,
                    "locations": locations,
                }
            )
        for rule in rules.filtered(lambda r: r.capacity_rule and r.active and r.product_id not in capacities):
            plan.append(
                {
                    "product": rule.product_id,
                    "rule": rule,
                    "operation": "reset" if rule.capacity_taken_over else "archive",
                    "min_qty": 0.0,
                    "max_qty": 0.0,
                    "locations": self.env["stock.location"],
                }
            )
        return plan

    def _apply_capacity_plan(self, plan):
        self.ensure_one()
        company = self.company_id
        route = self.env["stock.route"].search(
            [("use_this_for_auto_rules", "=", True), ("company_id", "in", [company.id, False])], limit=1
        )
        trigger = self.env["product.product"]._get_auto_rule_trigger()
        to_create = []
        for item in plan:
            rule = item["rule"]
            operation = item["operation"]
            if operation in ("manual", "unchanged"):
                continue
            if operation == "archive":
                rule.active = False
                continue
            if operation == "reset":
                rule.write(
                    {
                        "product_min_qty": 0.0,
                        "product_max_qty": 0.0,
                        "capacity_rule": False,
                        "capacity_taken_over": False,
                        "capacity_location_ids": [Command.clear()],
                    }
                )
                continue
            values = {"capacity_location_ids": [Command.set(item["locations"].ids)]}
            if operation == "shelves":
                rule.write(values)
                continue
            values.update(product_min_qty=item["min_qty"], product_max_qty=item["max_qty"], capacity_rule=True)
            if operation == "create":
                to_create.append(
                    {
                        **values,
                        "product_id": item["product"].id,
                        "location_id": self.lot_stock_id.id,
                        "warehouse_id": self.id,
                        "company_id": company.id,
                        "route_id": route.id,
                        "trigger": trigger,
                    }
                )
                continue
            if operation == "take_over":
                values["capacity_taken_over"] = True
            elif operation == "restore":
                values["active"] = True
            rule.write(values)
        if to_create:
            self.env["stock.warehouse.orderpoint"].with_company(company).create(to_create)
