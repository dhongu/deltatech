# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class ScheduledReportPreview(models.TransientModel):
    _name = "scheduled.report.preview"
    _description = "Scheduled Report Preview"

    report_id = fields.Many2one("scheduled.report", required=True, ondelete="cascade")
    # HTML generat din șablonul modulului, cu valorile escapate de QWeb
    body = fields.Html(compute="_compute_body", sanitize=False)

    @api.depends("report_id")
    @api.depends_context("uid", "lang")
    def _compute_body(self):
        for wizard in self:
            # mereu cu drepturile celui care se uită, nu ale destinatarilor
            report = wizard.report_id._with_rights_of(self.env.user)
            table = report._get_table()
            wizard.body = report.env["ir.qweb"]._render(
                "deltatech_scheduled_report.mail_body",
                {
                    "title": report.name,
                    "note": report.note,
                    "company": report.company_id or self.env.company,
                    "count": table["count"],
                    "table": report._render_table(table),
                    "truncated": table["count"] > report._limit_table(table)["shown"],
                    "shown": report._limit_table(table)["shown"],
                    "attachments": False,
                },
            )
