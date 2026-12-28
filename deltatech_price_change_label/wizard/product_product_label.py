# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class ProductProductLabel(models.TransientModel):
    _inherit = "product.product.label"

    label_shop_id = fields.Many2one("product.label.shop", "Store", readonly=True)
    pricelist_required = fields.Boolean(
        help="The price change documents target several pricelists: the pricelist of the labels must be chosen"
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_model = self.env.context.get("active_model")
        active_ids = self.env.context.get("active_ids", [])
        if active_model == "product.price.change":
            changes = self.env["product.price.change"].browse(active_ids)
            res["label_lines"] = self.get_price_change_lines(changes)
            pricelists = self.get_price_change_pricelists(changes)
            if len(pricelists) == 1:
                # the labels show the price confirmed in the pricelist, not the general sales price
                res["pricelist_id"] = pricelists.id
            elif len(pricelists) > 1:
                res["pricelist_required"] = True
        if active_model == "product.label.queue":
            lines = self.env["product.label.queue"].browse(active_ids)
            shop = lines.shop_id[:1]
            lines = lines.filtered(lambda line: line.shop_id == shop)
            res["label_shop_id"] = shop.id
            res["pricelist_id"] = shop.pricelist_id.id
            res["label_lines"] = [
                Command.create({"product_id": product.id, "quantity": 1}) for product in lines.product_id
            ]
        return res

    @api.model
    def get_price_change_lines(self, changes):
        """One label for each product with a changed price, the variants of a template included"""
        products = self.env["product.product"]
        for line in changes.line_ids:
            products |= line.product_id or line.product_template_id.product_variant_ids
        return [Command.create({"product_id": product.id, "quantity": 1}) for product in products]

    @api.model
    def get_price_change_pricelists(self, changes):
        """The pricelists whose prices are changed by the 'In pricelist' documents"""
        pricelists = self.env["product.pricelist"]
        for change in changes.filtered(lambda ch: ch.type == "pricelist"):
            for line in change.line_ids:
                pricelists |= line.pricelist_id or change.default_pricelist_id
        return pricelists

    def print_labels(self):
        if any(label.pricelist_required and not label.pricelist_id for label in self):
            raise UserError(
                self.env._(
                    "The price change documents target several pricelists. "
                    "Choose the pricelist whose prices are printed on the labels."
                )
            )
        res = super().print_labels()
        for label in self:
            shop = label.label_shop_id
            # with another price list the label does not show the price of the store
            if shop and label.pricelist_id == shop.pricelist_id:
                shop._mark_printed(label.label_lines.filtered(lambda line: line.quantity > 0).product_id)
        return res
