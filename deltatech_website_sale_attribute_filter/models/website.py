# © 2027 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class Website(models.Model):
    _inherit = "website"

    shop_filter_no_reload = fields.Boolean(
        string="Filter Without Page Reload",
        help="Attribute, tag and price filters of the shop update the product list in place, "
        "without loading the whole page again.",
    )
