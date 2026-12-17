# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from urllib.parse import urlparse

from odoo import api, models


class ProductImage(models.Model):
    _inherit = "product.image"

    @api.onchange("name")
    def onchange_name(self):
        parsed_url = urlparse(self.name or "")
        if parsed_url.scheme:
            data = self.product_tmpl_id._load_image_from_url(self.name)
            if data:
                self.name = self.name.split("/")[-1]
                self.image_1920 = data

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self.env["product.template"]._url_image_vals(dict(vals), "name") for vals in vals_list]
        return super().create(vals_list)

    def write(self, vals):
        if "name" in vals:
            vals = self.env["product.template"]._url_image_vals(dict(vals), "name")
        return super().write(vals)
