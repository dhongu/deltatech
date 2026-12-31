# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    github_path = fields.Char(string="GitHub Path", copy=False, readonly=True)
