# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    pos_supplier_codes = fields.Char(
        string="Vendor Codes in POS",
        compute="_compute_pos_supplier_codes",
        groups="point_of_sale.group_pos_user",
    )

    @api.depends("seller_ids.product_code")
    def _compute_pos_supplier_codes(self):
        for template in self:
            codes = template.seller_ids.mapped("product_code")
            template.pos_supplier_codes = " ".join(dict.fromkeys(code for code in codes if code))

    @api.model
    def _load_pos_data_fields(self, config):
        return [*super()._load_pos_data_fields(config), "pos_supplier_codes"]

    @api.model
    def _load_pos_self_data_fields(self, config):
        """The codes of the vendors stay at the register: the self-order page is public.

        Called only by `pos_self_order`, which adds the method to `pos.load.mixin`.
        """
        return [name for name in super()._load_pos_self_data_fields(config) if name != "pos_supplier_codes"]
