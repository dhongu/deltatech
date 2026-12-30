# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    dc_form_code = fields.Char(
        string="Declaration of Conformity Form Code",
        help="Code of the form in your quality management system, printed at the end of the "
        "Declaration of Conformity. Leave it empty to print no code.",
    )
