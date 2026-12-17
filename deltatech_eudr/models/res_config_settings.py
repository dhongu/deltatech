# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    eudr_role = fields.Selection(related="company_id.eudr_role", readonly=False)
    eudr_is_sme = fields.Boolean(related="company_id.eudr_is_sme", readonly=False)
    eudr_eori = fields.Char(related="company_id.eudr_eori", readonly=False)
    eudr_missing_policy = fields.Selection(related="company_id.eudr_missing_policy", readonly=False)
    eudr_traces_environment = fields.Selection(related="company_id.eudr_traces_environment", readonly=False)
    eudr_traces_username = fields.Char(related="company_id.eudr_traces_username", readonly=False)
    eudr_traces_auth_key = fields.Char(related="company_id.eudr_traces_auth_key", readonly=False)
    eudr_traces_client_id = fields.Char(related="company_id.eudr_traces_client_id", readonly=False)
    eudr_traces_key_expiry = fields.Date(related="company_id.eudr_traces_key_expiry", readonly=False)
