# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def action_view_vehicle_fitments(self):
        # the variant form is built on the template form, so it carries the Vehicles button too:
        # without the method here, any module extending the variant form failed to install
        return self.product_tmpl_id.action_view_vehicle_fitments()
