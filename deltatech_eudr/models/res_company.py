# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    eudr_role = fields.Selection(
        [("operator", "Operator"), ("downstream", "Downstream operator"), ("trader", "Trader")],
        string="EUDR default role",
        default="downstream",
    )
    eudr_is_sme = fields.Boolean(string="EUDR SME", default=True)
    eudr_eori = fields.Char(string="EORI number")
    eudr_missing_policy = fields.Selection(
        [("block", "Block validation"), ("warn", "Warn only")],
        string="Missing EUDR data on receipt",
        default="block",
        required=True,
    )
    eudr_traces_environment = fields.Selection(
        [("acceptance", "Acceptance (test)"), ("production", "Production")],
        string="TRACES environment",
        default="acceptance",
        required=True,
    )
    eudr_traces_username = fields.Char(string="TRACES username", groups="base.group_system")
    eudr_traces_auth_key = fields.Char(string="TRACES authentication key", groups="base.group_system")
    eudr_traces_client_id = fields.Char(string="TRACES web service client ID", groups="base.group_system")
    eudr_traces_key_expiry = fields.Date(string="Key valid until", groups="base.group_system")
