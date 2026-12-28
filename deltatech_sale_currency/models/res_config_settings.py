# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    sale_currency_print_rate = fields.Boolean(related="company_id.sale_currency_print_rate", readonly=False)
    sale_currency_print_totals = fields.Boolean(related="company_id.sale_currency_print_totals", readonly=False)
