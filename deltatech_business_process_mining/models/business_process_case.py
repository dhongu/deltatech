# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class BusinessProcessCase(models.Model):
    """One execution of a process: the events of one case record (e.g. a sales order)."""

    _name = "business.process.case"
    _description = "Business Process Mining Case"
    _check_company_auto = True
    _order = "date_last desc, id desc"

    process_id = fields.Many2one("business.process", required=True, ondelete="cascade", index=True)
    res_model = fields.Char(related="process_id.case_model_id.model", string="Case Model")
    res_id = fields.Many2oneReference(string="Case Record ID", model_field="res_model", required=True, index=True)
    name = fields.Char(string="Case")
    company_id = fields.Many2one("res.company", index=True)
    user_id = fields.Many2one("res.users", string="Responsible")
    date_start = fields.Datetime(string="Start", index=True)
    date_last = fields.Datetime(string="Last Event", index=True)
    duration_days = fields.Float(string="Days", digits=(16, 2))
    state = fields.Selection([("open", "Open"), ("closed", "Closed")], default="open", index=True)
    last_transaction_id = fields.Many2one("business.transaction", string="Last Activity")
    variant_id = fields.Many2one("business.process.variant", ondelete="set null", index=True)
    event_ids = fields.One2many("business.process.event", "case_id", string="Events")
    event_count = fields.Integer()
    attribute_value_ids = fields.One2many("business.process.case.attribute", "case_id", string="Attributes")
    sla_line_ids = fields.One2many("business.process.case.sla", "case_id", string="SLA")
    sla_breached = fields.Boolean(string="SLA Breached", index=True)
    conformant = fields.Boolean(index=True)
    dev_skipped = fields.Boolean(string="Skipped Activity")
    dev_wrong_order = fields.Boolean(string="Wrong Order")
    dev_rework = fields.Boolean(string="Rework Loop")
    dev_unexpected_end = fields.Boolean(string="Unexpected End")
    deviation = fields.Text(string="Deviations")
    amount = fields.Float(compute="_compute_amount", string="Amount")

    _process_res_unique = models.Constraint(
        "UNIQUE(process_id, res_id)",
        "A record can be only once a case of a process.",
    )

    def _compute_amount(self):
        for case in self:
            numeric = case.attribute_value_ids.filtered(lambda v: v.attribute_id.attr_type == "numeric")
            case.amount = numeric[:1].value_float

    # ------------------------------------------------------------------
    # Rebuild from events
    # ------------------------------------------------------------------
    def _mining_rebuild(self):
        """Recompute order, duration, state, variant, conformance, attributes and SLA of cases."""
        now = fields.Datetime.now()
        for process in self.process_id:
            cases = self.filtered(lambda c, p=process: c.process_id == p)
            process._mining_rebuild_cases(cases, now)

    def action_open_record(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self.res_model,
            "res_id": self.res_id,
            "view_mode": "form",
            "target": "current",
        }


class BusinessProcessCaseAttribute(models.Model):
    _name = "business.process.case.attribute"
    _description = "Business Process Mining Case Attribute"
    _order = "case_id, attribute_id"

    case_id = fields.Many2one("business.process.case", required=True, ondelete="cascade", index=True)
    attribute_id = fields.Many2one("business.process.attribute", required=True, ondelete="cascade", index=True)
    value_char = fields.Char(string="Value", index=True)
    value_float = fields.Float(string="Numeric Value")


class BusinessProcessCaseSla(models.Model):
    _name = "business.process.case.sla"
    _description = "Business Process Mining Case SLA"
    _order = "case_id, sla_id"

    case_id = fields.Many2one("business.process.case", required=True, ondelete="cascade", index=True)
    sla_id = fields.Many2one("business.process.sla", required=True, ondelete="cascade", index=True)
    date_from = fields.Datetime()
    date_to = fields.Datetime()
    elapsed_days = fields.Float(digits=(16, 2))
    completed = fields.Boolean()
    breached = fields.Boolean(index=True)
