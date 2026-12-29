# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class Website(models.Model):
    _inherit = "website"

    sale_order_grid = fields.Boolean(
        "Order Grid",
        help="Show the grid of variants on the page of the products that follow the setting of the website.",
    )
