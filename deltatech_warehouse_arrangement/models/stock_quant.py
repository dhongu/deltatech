# ©  2024 Terrabit
#              Dan Stoica <danila(@)terrabit(.)ro
# See README.rst file on addons root folder for license details


from odoo import api, fields, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    loc_storehouse_id = fields.Many2one(
        "warehouse.location.storehouse", compute="_compute_loc_storehouse_id", store=True
    )
    loc_zone_id = fields.Many2one("warehouse.location.zone", related="lot_id.loc_zone_id", store=True)
    loc_shelf_id = fields.Many2one("warehouse.location.shelf", related="lot_id.loc_shelf_id", store=True)
    loc_section_id = fields.Many2one("warehouse.location.section", related="lot_id.loc_section_id", store=True)
    loc_rack_id = fields.Many2one("warehouse.location.rack", related="lot_id.loc_rack_id", store=True)

    @api.depends("lot_id.loc_storehouse_id", "product_id.loc_storehouse_id")
    def _compute_loc_storehouse_id(self):
        # the storehouse follows the lot, like zone/shelf/section/rack; the product default only for untracked stock
        for quant in self:
            quant.loc_storehouse_id = (
                quant.lot_id.loc_storehouse_id if quant.lot_id else quant.product_id.loc_storehouse_id
            )
