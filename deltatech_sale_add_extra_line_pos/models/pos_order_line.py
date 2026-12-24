# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class PosOrderLine(models.Model):
    _inherit = "pos.order.line"

    is_extra_line = fields.Boolean(
        copy=False,
        help="Technical field: the line was generated in the POS as the extra line of the products "
        "of the order. A line of the same product added by the cashier is not flagged.",
    )

    @api.model
    def _load_pos_data_fields(self, config):
        return super()._load_pos_data_fields(config) + ["is_extra_line"]
