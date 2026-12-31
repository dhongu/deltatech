# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class ProductProductLabel(models.TransientModel):
    _inherit = "product.product.label"

    pricelist_required = fields.Boolean(
        help="The price change documents target several pricelists: the pricelist of the labels must be chosen"
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get("active_model") == "product.price.change":
            changes = self.env["product.price.change"].browse(self.env.context.get("active_ids", []))
            res["label_lines"] = self.get_price_change_lines(changes)
            pricelists = self.get_price_change_pricelists(changes)
            if len(pricelists) == 1:
                # the labels show the price confirmed in the pricelist, not the general sales price
                res["pricelist_id"] = pricelists.id
            elif len(pricelists) > 1:
                res["pricelist_required"] = True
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
        return super().print_labels()
