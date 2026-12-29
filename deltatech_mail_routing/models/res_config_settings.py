# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    mail_routing_keep_unrouted = fields.Boolean(
        "Keep Emails without a Destination", config_parameter="deltatech_mail_routing.keep_unrouted"
    )
    mail_routing_keep_catchall = fields.Boolean(
        "Keep Emails Sent to the Catchall", config_parameter="deltatech_mail_routing.keep_catchall"
    )
