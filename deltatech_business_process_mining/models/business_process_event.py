# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class BusinessProcessEvent(models.Model):
    _name = "business.process.event"
    _description = "Business Process Mining Event"
    _check_company_auto = True
    _order = "case_id, sequence, date, id"

    case_id = fields.Many2one("business.process.case", required=True, ondelete="cascade", index=True)
    process_id = fields.Many2one("business.process", required=True, ondelete="cascade", index=True)
    transaction_id = fields.Many2one("business.transaction", required=True, ondelete="cascade", index=True)
    rule_id = fields.Many2one("business.transaction.event.rule", ondelete="set null", index=True)
    date = fields.Datetime(required=True, index=True)
    sequence = fields.Integer(help="Position of the event in its case, starting at 1.")
    source_model = fields.Char()
    source_res_id = fields.Many2oneReference(model_field="source_model", string="Source Record ID")
    source_name = fields.Char(string="Source Document")
    company_id = fields.Many2one(related="case_id.company_id", store=True)

    def action_open_source(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self.source_model,
            "res_id": self.source_res_id,
            "view_mode": "form",
            "target": "current",
        }
