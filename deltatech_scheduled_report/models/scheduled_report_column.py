# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class ScheduledReportColumn(models.Model):
    _name = "scheduled.report.column"
    _description = "Scheduled Report Column"
    _order = "sequence, id"

    report_id = fields.Many2one("scheduled.report", required=True, ondelete="cascade", index=True)
    model = fields.Selection(related="report_id.model")
    sequence = fields.Integer(default=100)
    field_name = fields.Char(string="Field", required=True)
    field_label = fields.Char(string="Column", compute="_compute_field_label")
    name = fields.Char(
        string="Title", translate=True, help="Empty: the name of the field, in the language of the recipient."
    )
    total = fields.Boolean(help="Subtotal on each group and total at the end, for the numeric fields.")

    @api.depends("field_name", "report_id.model")
    @api.depends_context("lang", "uid")
    def _compute_field_label(self):
        for column in self:
            model = column.report_id.model
            info = self.env[model].fields_get([column.field_name], ["string"]) if model in self.env else {}
            column.field_label = info.get(column.field_name, {}).get("string") or column.field_name

    @api.constrains("field_name")
    def _check_field_name(self):
        self.report_id._check_definition()

    @api.model_create_multi
    def create(self, vals_list):
        columns = super().create(vals_list)
        columns.report_id._check_run_user_rights()
        return columns

    def write(self, vals):
        self.report_id._check_run_user_rights()
        result = super().write(vals)
        self.report_id._check_run_user_rights()
        return result

    @api.ondelete(at_uninstall=False)
    def _unlink_check_rights(self):
        self.report_id._check_run_user_rights()
