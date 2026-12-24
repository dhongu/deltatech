# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class BusinessProcessStep(models.Model):
    _inherit = "business.process.step"

    mining_optional = fields.Boolean(
        string="Optional (mining)",
        help="Process mining: a case that skips this step is not reported as a deviation.",
    )
    mining_parallel_group = fields.Char(
        string="Parallel Group (mining)",
        help="Process mining: consecutive steps with the same group may happen in any order.",
    )
