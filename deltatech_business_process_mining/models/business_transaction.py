# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class BusinessTransaction(models.Model):
    _inherit = "business.transaction"

    event_rule_ids = fields.One2many(
        "business.transaction.event.rule",
        "transaction_id",
        string="Event Rules",
        help="How this transaction is recognised in the history of Odoo documents.",
    )
