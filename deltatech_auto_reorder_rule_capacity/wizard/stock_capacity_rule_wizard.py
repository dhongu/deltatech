# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
from odoo.exceptions import ValidationError

OPERATIONS = [
    ("create", "New rule"),
    ("take_over", "Take over the empty rule"),
    ("update", "Update"),
    ("shelves", "Update the shelves"),
    ("restore", "Restore"),
    ("archive", "Archive"),
    ("reset", "Back to 0"),
    ("manual", "Made by hand"),
    ("unchanged", "No change"),
]
NO_CHANGE = ("manual", "unchanged")


class StockCapacityRuleWizard(models.TransientModel):
    _name = "stock.capacity.rule.wizard"
    _description = "Rules from Capacity"

    warehouse_id = fields.Many2one("stock.warehouse", string="Warehouse", required=True, readonly=True)
    min_percent = fields.Float(
        string="Minimum (% of the maximum)",
        compute="_compute_min_percent",
        store=True,
        readonly=False,
        help="The minimum of each rule, as a percentage of the capacity. The value is kept on the warehouse.",
    )
    take_over = fields.Boolean(
        string="Take over the empty rules",
        default=True,
        help="Also use the rules with minimum and maximum 0, such as those created automatically with each new "
        "product. Otherwise they are treated as made by hand.",
    )
    line_ids = fields.One2many(
        "stock.capacity.rule.wizard.line", "wizard_id", string="Rules", compute="_compute_line_ids", store=True
    )
    has_changes = fields.Boolean(compute="_compute_has_changes")

    @api.depends("warehouse_id")
    def _compute_min_percent(self):
        for wizard in self:
            wizard.min_percent = wizard.warehouse_id.capacity_min_percent

    @api.depends("warehouse_id", "min_percent", "take_over")
    def _compute_line_ids(self):
        order = [operation for operation, _label in OPERATIONS]
        for wizard in self:
            lines = [Command.clear()]
            if wizard.warehouse_id and 0 <= wizard.min_percent <= 100:
                plan = wizard.warehouse_id._get_capacity_plan(wizard.min_percent, wizard.take_over)
                plan.sort(key=lambda item: (order.index(item["operation"]), item["product"].display_name))
                lines += [
                    Command.create(
                        {
                            "product_id": item["product"].id,
                            "operation": item["operation"],
                            "current_min_qty": item["rule"].product_min_qty,
                            "current_max_qty": item["rule"].product_max_qty,
                            "min_qty": item["min_qty"],
                            "max_qty": item["max_qty"],
                            "location_ids": [Command.set(item["locations"].ids)],
                        }
                    )
                    for item in plan
                ]
            wizard.line_ids = lines

    @api.depends("line_ids.operation")
    def _compute_has_changes(self):
        for wizard in self:
            wizard.has_changes = any(line.operation not in NO_CHANGE for line in wizard.line_ids)

    @api.constrains("min_percent")
    def _check_min_percent(self):
        if any(not 0 <= wizard.min_percent <= 100 for wizard in self):
            raise ValidationError(self.env._("The minimum must be between 0 and 100% of the maximum."))

    def action_apply(self):
        self.ensure_one()
        warehouse = self.warehouse_id
        warehouse.capacity_min_percent = self.min_percent
        # calculated again: the stock may have changed since the preview
        warehouse._apply_capacity_plan(warehouse._get_capacity_plan(self.min_percent, self.take_over))
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_orderpoint")
        action.update(
            name=self.env._("Rules from Capacity"),
            domain=[("location_id", "=", warehouse.lot_stock_id.id), ("capacity_rule", "=", True)],
            context={},
        )
        return action


class StockCapacityRuleWizardLine(models.TransientModel):
    _name = "stock.capacity.rule.wizard.line"
    _description = "Rules from Capacity Line"

    wizard_id = fields.Many2one("stock.capacity.rule.wizard", required=True, ondelete="cascade")
    product_id = fields.Many2one("product.product", string="Product", required=True, ondelete="cascade")
    uom_id = fields.Many2one(related="product_id.uom_id", string="Unit")
    operation = fields.Selection(OPERATIONS, string="Operation", required=True)
    current_min_qty = fields.Float(string="Current Min", digits="Product Unit")
    current_max_qty = fields.Float(string="Current Max", digits="Product Unit")
    min_qty = fields.Float(string="New Min", digits="Product Unit")
    max_qty = fields.Float(string="New Max", digits="Product Unit")
    location_ids = fields.Many2many("stock.location", string="Capacity Locations")
