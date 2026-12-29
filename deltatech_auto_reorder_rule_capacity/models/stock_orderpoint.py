# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    capacity_rule = fields.Boolean(
        string="From Capacity",
        copy=False,
        help="The minimum and the maximum are set by the Rules from Capacity action of the warehouse. "
        "Untick it to keep the quantities you enter by hand.",
    )
    capacity_taken_over = fields.Boolean(
        string="Existing Rule Taken Over",
        copy=False,
        help="The rule existed with minimum and maximum 0 before the action. When the product has no capacity "
        "anymore, it goes back to 0 instead of being archived.",
    )
    # An empty shelf still belongs to its product: without this, a product that is out of stock
    # would lose its capacity, and its rule, exactly when it has to be ordered.
    capacity_location_ids = fields.Many2many(
        "stock.location",
        "stock_orderpoint_capacity_location_rel",
        "orderpoint_id",
        "location_id",
        string="Capacity Locations",
        copy=False,
        help="Locations whose capacity gives the maximum of the rule. They still count after they are emptied.",
    )
