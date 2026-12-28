# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta

from odoo import api, fields, models

KEEP_DAYS = 365


class ScheduledReportLog(models.Model):
    _name = "scheduled.report.log"
    _description = "Scheduled Report Sending"
    _order = "date desc, id desc"
    _rec_name = "recipient"

    report_id = fields.Many2one("scheduled.report", required=True, ondelete="cascade", index=True, readonly=True)
    company_id = fields.Many2one(related="report_id.company_id")
    date = fields.Datetime(default=fields.Datetime.now, required=True, readonly=True)
    source = fields.Selection([("schedule", "Schedule"), ("manual", "Send now")], required=True, readonly=True)
    recipient = fields.Char(readonly=True)
    access_user_id = fields.Many2one("res.users", string="Access Rights Of", readonly=True, ondelete="set null")
    record_count = fields.Integer(string="Records", readonly=True)
    state = fields.Selection(
        [
            ("sent", "Handed to the mail queue"),
            ("empty", "Empty, not sent"),
            ("blocked", "Blocked by access rights"),
            ("failed", "Failed"),
        ],
        required=True,
        readonly=True,
    )
    message = fields.Char(readonly=True)

    @api.autovacuum
    def _gc_logs(self):
        self.search([("date", "<", fields.Datetime.now() - timedelta(days=KEEP_DAYS))], limit=10000).unlink()
