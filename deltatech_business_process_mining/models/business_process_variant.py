# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class BusinessProcessVariant(models.Model):
    _name = "business.process.variant"
    _description = "Business Process Mining Variant"
    _order = "process_id, case_count desc, id"

    process_id = fields.Many2one("business.process", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Path", required=True)
    signature = fields.Char(required=True, index=True, help="Comma separated transaction ids, in order.")
    case_count = fields.Integer(string="Cases")
    case_ids = fields.One2many("business.process.case", "variant_id", string="Cases List")
    company_id = fields.Many2one(related="process_id.company_id", store=True)

    _process_signature_unique = models.Constraint(
        "UNIQUE(process_id, signature)",
        "A variant must be unique per process.",
    )

    def action_view_cases(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "deltatech_business_process_mining.action_business_process_case"
        )
        action["domain"] = [("variant_id", "=", self.id)]
        return action
