# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class BusinessProcessSla(models.Model):
    _name = "business.process.sla"
    _description = "Business Process Mining SLA"
    _order = "process_id, sequence, id"

    process_id = fields.Many2one("business.process", required=True, ondelete="cascade", index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True)
    from_transaction_id = fields.Many2one("business.transaction", string="From", required=True)
    to_transaction_id = fields.Many2one("business.transaction", string="To", required=True)
    limit_days = fields.Float(string="Limit (days)", required=True, default=1.0)
