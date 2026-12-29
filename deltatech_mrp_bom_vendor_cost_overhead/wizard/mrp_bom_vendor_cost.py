# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class MrpBomVendorCost(models.TransientModel):
    _inherit = "mrp.bom.vendor.cost"

    include_overhead = fields.Boolean(
        default=True,
        help="Add the overhead, utilities and salaries from the Costs tab of the bills of materials.",
    )

    @api.model
    def _get_option_fields(self):
        return super()._get_option_fields() + ["include_overhead"]
