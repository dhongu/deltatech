# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = "product.product"

    variant_pos_ok = fields.Boolean(
        string="Variant Available in POS",
        default=True,
        tracking=True,
        help="Untick to retire only this variant from the Point of Sale. The variant stays active: "
        "its stock, prices and existing orders are kept.",
    )

    @api.model
    def _get_variant_ok_fields(self):
        return {**super()._get_variant_ok_fields(), "variant_pos_ok": "available_in_pos"}

    @api.model
    def _load_pos_data_fields(self, config):
        return [*super()._load_pos_data_fields(config), "variant_sale_ok", "variant_pos_ok"]
