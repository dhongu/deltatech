# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import ast
import json
from zoneinfo import ZoneInfo

from lxml import etree

from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Domain
from odoo.tools.mail import email_split_and_format_normalize
from odoo.tools.safe_eval import datetime as safe_datetime
from odoo.tools.safe_eval import dateutil as safe_dateutil
from odoo.tools.safe_eval import safe_eval
from odoo.tools.safe_eval import time as safe_time

from odoo.addons.base.models.res_partner import _tz_get

from . import schedule_tools

COLUMN_TYPES = (
    "char",
    "text",
    "html",
    "selection",
    "boolean",
    "integer",
    "float",
    "monetary",
    "date",
    "datetime",
    "many2one",
    "many2many",
    "one2many",
)
GROUP_TYPES = ("char", "selection", "boolean", "integer", "date", "datetime", "many2one")


class ScheduledReport(models.Model):
    _name = "scheduled.report"
    _description = "Scheduled Report"
    _inherit = ["mail.thread"]
    _order = "name, id"
    _check_company_auto = True

    name = fields.Char(required=True, translate=True, tracking=True)
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company",
        default=lambda self: self.env.company,
        help="The report contains only the records of this company. Empty: all the companies of the user whose "
        "access rights are used.",
    )
    user_id = fields.Many2one(
        "res.users", string="Owner", required=True, default=lambda self: self.env.user, copy=False, tracking=True
    )
    run_user_id = fields.Many2one(
        "res.users",
        string="Run As",
        required=True,
        default=lambda self: self.env.user,
        copy=False,
        tracking=True,
        check_company=True,
        domain=[("share", "=", False)],
        help="Contacts and external addresses receive what this user can read. Only an administrator can choose "
        "another user.",
    )

    # conținut
    model = fields.Selection(selection="_selection_model", string="List of", required=True)
    import_filter_id = fields.Many2one(
        "ir.filters",
        string="Import a Favorite",
        store=False,
        help="Copies the domain, the grouping and the order of a favorite search.",
    )
    domain = fields.Char(default="[]", required=True)
    date_field = fields.Char(string="Period Applied On")
    period = fields.Selection(
        [
            ("today", "Today"),
            ("yesterday", "Yesterday"),
            ("this_week", "This week"),
            ("last_week", "Last week"),
            ("this_month", "This month"),
            ("last_month", "Last month"),
            ("last_30_days", "Last 30 days"),
            ("next_7_days", "Next 7 days"),
            ("overdue", "Overdue (before today)"),
        ],
    )
    group_field = fields.Char(string="Group By")
    group_interval = fields.Selection(
        [("day", "Day"), ("week", "Week"), ("month", "Month"), ("year", "Year")],
        string="Date Interval",
        default="month",
        required=True,
    )
    group_field_is_date = fields.Boolean(compute="_compute_group_field_is_date")
    sort_field = fields.Char(string="Order By")
    sort_desc = fields.Boolean(string="Descending")
    column_ids = fields.One2many("scheduled.report.column", "report_id", string="Columns", copy=True)

    # programare
    frequency = fields.Selection(
        [
            ("daily", "Every day"),
            ("workdays", "Monday to Friday"),
            ("weekly", "Every week"),
            ("monthly", "Every month"),
            ("cron", "Cron expression"),
        ],
        required=True,
        default="weekly",
    )
    weekday = fields.Selection(
        [
            ("1", "Monday"),
            ("2", "Tuesday"),
            ("3", "Wednesday"),
            ("4", "Thursday"),
            ("5", "Friday"),
            ("6", "Saturday"),
            ("7", "Sunday"),
        ],
        default="1",
    )
    month_day = fields.Integer(
        string="Day of the Month", default=1, help="In the shorter months, the last day of the month is used."
    )
    hour = fields.Float(string="Time", default=8.0)
    cron_expression = fields.Char(
        help="Minute, hour, day of the month, month, day of the week (0 = Sunday). "
        "For example 0 8 * * 1-5: Monday to Friday, at 8:00.",
    )
    tz = fields.Selection(
        _tz_get, string="Timezone", required=True, default=lambda self: self.env.user.tz or "Europe/Bucharest"
    )
    next_run = fields.Datetime(string="Next Sending", compute="_compute_next_run", store=True, index=True)

    # destinatari
    recipient_user_ids = fields.Many2many(
        "res.users",
        string="Users",
        check_company=True,
        domain=[("share", "=", False)],
        help="Each user receives the records they can read, in their language and timezone.",
    )
    send_to_responsible = fields.Boolean(
        string="Send to the Responsible", help="Each responsible user receives only their own records."
    )
    responsible_field = fields.Char(string="Responsible Field")
    # fără check_company: contactul e doar o adresă, iar un raport fără companie ar refuza contactele cu companie
    recipient_partner_ids = fields.Many2many("res.partner", string="Contacts")
    recipient_emails = fields.Char(string="Other Addresses", help="Separated by commas.")

    # format
    format_table = fields.Boolean(string="Table in the E-mail", default=True)
    format_xlsx = fields.Boolean(string="XLSX", help="Only for the users who are allowed to export data.")
    format_pdf = fields.Boolean(string="PDF")
    skip_empty = fields.Boolean(string="Send Only If Not Empty", default=True)
    note = fields.Text(string="Introduction", translate=True, help="Text shown above the table.")

    log_ids = fields.One2many("scheduled.report.log", "report_id", string="Sending Log")

    _hour_range = models.Constraint("CHECK(hour >= 0 AND hour < 24)", "The time must be between 00:00 and 23:59.")
    _month_day_range = models.Constraint(
        "CHECK(month_day BETWEEN 1 AND 31)", "The day of the month must be between 1 and 31."
    )
    _one_format = models.Constraint(
        "CHECK(format_table OR format_xlsx OR format_pdf)", "Choose at least one format of the report."
    )

    @api.model
    def _selection_model(self):
        return [
            (model, name)
            for model, name in self.env["ir.filters"]._list_all_models()
            if model in self.env and not self.env[model]._transient and not self.env[model]._abstract
        ]

    # ------------------------------------------------------------------
    # definiția raportului
    # ------------------------------------------------------------------

    @api.depends("model", "group_field")
    def _compute_group_field_is_date(self):
        for report in self:
            field = report._get_field(report.group_field)
            report.group_field_is_date = bool(field and field.type in ("date", "datetime"))

    def _get_field(self, name):
        self.ensure_one()
        # definiția raportului nu conține date: destinatarul nu are drepturi pe ea
        model = self.sudo().model
        return self.env[model]._fields.get(name) if model in self.env and name else None

    def _eval_domain(self, today):
        """The domain, evaluated for the user of the environment."""
        self.ensure_one()
        return Domain(
            safe_eval(
                self.sudo().domain or "[]",
                {
                    "uid": self.env.uid,
                    "context_today": lambda: today,
                    "datetime": safe_datetime,
                    "time": safe_time,
                    "relativedelta": safe_dateutil.relativedelta.relativedelta,
                },
            )
        )

    @api.constrains(
        "model",
        "domain",
        "date_field",
        "period",
        "group_field",
        "sort_field",
        "send_to_responsible",
        "responsible_field",
        "column_ids",
    )
    def _check_definition(self):
        for report in self:
            model = self.env[report.model]
            try:
                report._eval_domain(fields.Date.context_today(report)).validate(model)
            except Exception as error:
                raise ValidationError(self.env._("The filter of the report is not valid: %s", error)) from error
            if report.period and not report.date_field:
                raise ValidationError(self.env._("Choose the date field on which the period is applied."))
            report._check_field(report.date_field, ("date", "datetime"))
            report._check_field(report.group_field, GROUP_TYPES)
            report._check_field(report.sort_field, GROUP_TYPES + ("float", "monetary"))
            if report.send_to_responsible:
                if not report.responsible_field:
                    raise ValidationError(self.env._("Choose the field with the responsible user."))
                report._check_field(report.responsible_field, ("many2one",), comodel="res.users")
            for column in report.column_ids:
                report._check_field(column.field_name, COLUMN_TYPES, stored=False)

    def _check_field(self, name, types, stored=True, comodel=None):
        if not name:
            return
        field = self._get_field(name)
        if (
            not field
            or field.type not in types
            or (stored and not (field.store and field.column_type))
            or (comodel and field.comodel_name != comodel)
        ):
            raise ValidationError(self.env._("The field %(field)s cannot be used here.", field=name))

    @api.constrains("run_user_id")
    def _check_run_user(self):
        for user in self.run_user_id:
            if user._is_superuser() or user.share:
                raise ValidationError(self.env._("The report must run with the rights of an internal user."))

    @api.constrains("recipient_emails")
    def _check_recipient_emails(self):
        for report in self:
            values = [value for value in (report.recipient_emails or "").split(",") if value.strip()]
            if any(len(email_split_and_format_normalize(value)) != 1 for value in values):
                raise ValidationError(self.env._("Write the addresses separated by commas."))

    @api.onchange("model")
    def _onchange_model(self):
        if self.import_filter_id.model_id != self.model:
            self.import_filter_id = False
            self.domain = "[]"
            self.date_field = self.period = self.group_field = self.sort_field = self.responsible_field = False
            self.send_to_responsible = False
        self.column_ids = [Command.clear()] + [Command.create(vals) for vals in self._get_default_columns()]

    @api.onchange("import_filter_id")
    def _onchange_import_filter(self):
        favorite = self.import_filter_id
        if not favorite:
            return
        if self.model != favorite.model_id:
            self.model = favorite.model_id
            self.date_field = self.period = self.responsible_field = False
            self.send_to_responsible = False
            self.column_ids = [Command.clear()] + [Command.create(vals) for vals in self._get_default_columns()]
        self.name = self.name or favorite.name
        self.domain = favorite.domain
        group_by = ast.literal_eval(favorite.context or "{}").get("group_by") or []
        group_by = [group_by] if isinstance(group_by, str) else group_by
        name, _sep, interval = (group_by[0] if group_by else "").partition(":")
        self.group_field = name if self._is_usable(name, GROUP_TYPES) else False
        if interval in ("day", "week", "month", "year"):
            self.group_interval = interval
        sort = json.loads(favorite.sort or "[]")
        name, _sep, direction = (sort[0] if sort else "").partition(" ")
        self.sort_field = name if self._is_usable(name, GROUP_TYPES + ("float", "monetary")) else False
        self.sort_desc = direction.strip().lower().startswith("desc")

    def _is_usable(self, name, types):
        field = self._get_field(name)
        return bool(field and field.type in types and field.store and field.column_type)

    def _get_default_columns(self):
        """The visible columns of the list view of the model."""
        self.ensure_one()
        if not self.model or not self.env[self.model].has_access("read"):
            return []
        model = self.env[self.model]
        arch = etree.fromstring(model.get_view(view_type="list")["arch"])
        columns, seen = [], set()
        for node in arch.iterchildren("field"):
            name = node.get("name")
            field = model._fields.get(name)
            hidden = node.get("optional") == "hide" or any(
                node.get(attribute) in ("1", "True", "true") for attribute in ("invisible", "column_invisible")
            )
            if hidden or name in seen or not field or field.type not in COLUMN_TYPES or node.get("widget") == "handle":
                continue
            if field.relational and field.comodel_name == "mail.activity":
                continue
            seen.add(name)
            columns.append({"sequence": len(columns), "field_name": name, "total": bool(node.get("sum"))})
        return columns or [{"field_name": model._rec_name or "display_name"}]

    def action_reset_columns(self):
        self.ensure_one()
        self.column_ids = [Command.clear()] + [Command.create(vals) for vals in self._get_default_columns()]

    # ------------------------------------------------------------------
    # programarea
    # ------------------------------------------------------------------

    def _get_next_run(self, after):
        """First sending after `after` (naive UTC); None if the expression never matches."""
        self.ensure_one()
        if self.frequency == "cron":
            match, times = schedule_tools.cron_matcher(self.cron_expression)
        else:
            minutes = min(round(self.hour * 60), 24 * 60 - 1)
            times = [safe_datetime.time(minutes // 60, minutes % 60)]
            weekday = int(self.weekday or 1)
            match = {
                "daily": lambda day: True,
                "workdays": lambda day: day.isoweekday() <= 5,
                "weekly": lambda day: day.isoweekday() == weekday,
                "monthly": schedule_tools.month_day_matcher(self.month_day),
            }[self.frequency]
        return schedule_tools.next_occurrence(match, times, after, ZoneInfo(self.tz))

    @api.depends("active", "frequency", "weekday", "month_day", "hour", "cron_expression", "tz")
    def _compute_next_run(self):
        now = fields.Datetime.now()
        for report in self:
            try:
                report.next_run = report.active and report.frequency and report.tz and report._get_next_run(now)
            except ValueError:
                report.next_run = False

    @api.constrains("frequency", "cron_expression", "tz")
    def _check_cron_expression(self):
        for report in self.filtered(lambda r: r.frequency == "cron"):
            try:
                found = report._get_next_run(fields.Datetime.now())
            except ValueError:
                found = None
            if not found:
                raise ValidationError(
                    self.env._(
                        "The cron expression %s is not valid. Write 5 numeric fields, for example 0 8 * * 1-5.",
                        report.cron_expression or "",
                    )
                )

    # ------------------------------------------------------------------
    # drepturi
    # ------------------------------------------------------------------

    # câmpuri fără efect asupra datelor trimise sau a destinatarilor
    _FREE_FIELDS = frozenset({"active"})

    def _check_run_user_rights(self):
        """The contacts receive what the "Run As" user can read: nobody else may change such a report, or
        they could send themselves data they are not allowed to read."""
        if self.env.su or self.env.user.has_group("base.group_system"):
            return
        if any(report.run_user_id != self.env.user for report in self.sudo()):
            raise AccessError(
                self.env._(
                    "This report runs with the access rights of another user: only that user or an administrator "
                    "can change it."
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        reports = super().create(vals_list)
        reports._check_run_user_rights()
        for report in reports.filtered(lambda r: not r.column_ids):
            report.column_ids = [Command.create(vals) for vals in report._get_default_columns()]
        return reports

    def write(self, vals):
        restricted = set(vals) - self._FREE_FIELDS
        if restricted:
            self._check_run_user_rights()
        result = super().write(vals)
        if restricted:
            self._check_run_user_rights()
        return result

    def copy_data(self, default=None):
        vals_list = super().copy_data(default=default)
        return [
            dict(vals, name=self.env._("%s (copy)", report.name)) for report, vals in zip(self, vals_list, strict=True)
        ]

    # ------------------------------------------------------------------
    # butoane
    # ------------------------------------------------------------------

    def action_preview(self):
        self.ensure_one()
        wizard = self.env["scheduled.report.preview"].create({"report_id": self.id})
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Preview: %s", self.name),
            "res_model": "scheduled.report.preview",
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_send_now(self):
        self.ensure_one()
        self.check_access("write")
        if not self._has_recipients():
            raise UserError(self.env._("The report has no recipients."))
        self.sudo()._deliver("manual")
        # fără numere pe destinatar: autorul nu are voie să afle ce pot citi ceilalți
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": self.env._("The report was processed. The e-mails are sent in the next minutes."),
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def _has_recipients(self):
        self.ensure_one()
        return bool(
            self.recipient_user_ids
            or self.send_to_responsible
            or self.recipient_partner_ids
            or (self.recipient_emails or "").strip()
        )
