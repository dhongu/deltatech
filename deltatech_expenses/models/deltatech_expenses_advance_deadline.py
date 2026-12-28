# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date


class DeltatechExpensesDeduction(models.Model):
    """Justification deadline of the cash advance (Decree 209/1976 art. 29) and the control of a new advance
    given to an employee who did not justify the previous one (art. 30)."""

    _inherit = "deltatech.expenses.deduction"

    # zile lucrătoare de la data de referință, exclusiv ziua aceea (art. 29 alin. (1) lit. a, b, d, e)
    _JUSTIFY_WORKING_DAYS = {"local": 4, "travel": 3, "protocol": 4}

    advance_type = fields.Selection(
        [("local", "Expenses in the locality"), ("travel", "Travel"), ("protocol", "Protocol")],
        string="Advance Type",
        compute="_compute_advance_type",
        store=True,
        readonly=False,
        precompute=True,
        help="Sets the justification deadline (Decree 209/1976 art. 29): 4 working days from the advance for "
        "expenses in the locality, 3 working days from the return for a travel or for expenses outside the "
        "locality, 4 working days from the end of a protocol action.",
    )
    date_return = fields.Date(
        string="Return / End Date",
        copy=False,
        help="The day the employee returned from the travel, or the last day of the protocol action. "
        "Without it, the deadline cannot be calculated.",
    )
    date_justify_deadline = fields.Date(
        string="Justification Deadline",
        compute="_compute_date_justify_deadline",
        store=True,
        index=True,
        help="Last day to justify the advance. Saturdays, Sundays and the public holidays of the company "
        "working schedule are not counted.",
    )
    justify_overdue = fields.Boolean(string="Deadline Exceeded", compute="_compute_justify_overdue")
    justify_reminder_deadline = fields.Date(copy=False, readonly=True)

    unjustified_advance_info = fields.Char(compute="_compute_unjustified_advance_info")
    art30_exception = fields.Boolean(
        string="Exception (art. 30)",
        copy=False,
        tracking=True,
        help="Decree 209/1976 art. 30 allows a new advance before the previous one is justified only when a "
        "travel is extended, for several protocol actions in the same period, or for tickets with a "
        "reserved seat.",
    )
    art30_exception_reason = fields.Char(string="Exception Reason", copy=False, tracking=True)

    @api.depends("travel_order")
    def _compute_advance_type(self):
        for expenses in self:
            if expenses.travel_order:
                expenses.advance_type = "travel"
            elif not expenses.advance_type:
                expenses.advance_type = "local"

    @api.depends(
        "advance_type",
        "date_advance",
        "date_return",
        "advance",
        "settlement_mode",
        "no_payment_moves",
        "company_id",
    )
    def _compute_date_justify_deadline(self):
        to_compute = {}
        for expenses in self:
            start = expenses.date_advance if expenses.advance_type == "local" else expenses.date_return
            days = self._JUSTIFY_WORKING_DAYS.get(expenses.advance_type)
            # termenul e al avansului de pe decont: fără note de plată, avansul nu trece prin decont
            has_advance = expenses.advance > 0 and not expenses.no_payment_moves
            if has_advance and days and start:
                company = expenses.company_id or self.env.company
                to_compute.setdefault(company, []).append((expenses, start, days))
            else:
                expenses.date_justify_deadline = False
        for company, items in to_compute.items():
            # o singură căutare a sărbătorilor pe firmă, pentru toate deconturile ei
            starts = [start for _expenses, start, _days in items]
            tz, leaves = self._get_public_holidays(company, min(starts), max(starts) + timedelta(days=60))
            for expenses, start, days in items:
                expenses.date_justify_deadline = self._add_working_days(start, days, tz, leaves)

    @api.model
    def _get_public_holidays(self, company, date_from, date_to):
        """The time zone of the company and the public holidays of its working schedule, as UTC intervals."""
        # sudo: angajatul nu are neapărat drept de citire pe programul de lucru al companiei
        calendar = company.sudo().resource_calendar_id
        leaves = (
            self.env["resource.calendar.leaves"]
            .sudo()
            .search(
                [
                    ("resource_id", "=", False),
                    ("company_id", "in", (False, company.id)),
                    ("calendar_id", "in", (False, calendar.id)),
                    ("date_to", ">=", datetime.combine(date_from, time.min)),
                    ("date_from", "<=", datetime.combine(date_to, time.max)),
                ]
            )
        )
        # în 20.0 fusul orar e pe companie, nu pe programul de lucru
        tz = ZoneInfo(company.sudo()._get_company_tz())
        return tz, [(leave.date_from, leave.date_to) for leave in leaves]

    @api.model
    def _add_working_days(self, start, days, tz, leaves):
        """The date after `days` working days from `start`, which is not counted."""

        def is_working_day(day):
            if day.weekday() >= 5:
                return False
            # o zi e sărbătoare dacă intervalul acoperă amiaza ei, în fusul orar al companiei
            noon = datetime.combine(day, time(12), tzinfo=tz).astimezone(UTC).replace(tzinfo=None)
            return not any(date_from <= noon <= date_to for date_from, date_to in leaves)

        day = start
        while days:
            day += timedelta(days=1)
            if is_working_day(day):
                days -= 1
        return day

    @api.depends("state", "date_justify_deadline")
    def _compute_justify_overdue(self):
        today = fields.Date.context_today(self)
        for expenses in self:
            deadline = expenses.date_justify_deadline
            expenses.justify_overdue = bool(expenses.state == "advance" and deadline and deadline < today)

    def _get_unjustified_advances(self):
        """The other advances of the employee which are not settled yet, and the debit balance on 542."""
        self.ensure_one()
        # sudo: aprobatorul nu are neapărat drept de citire pe jurnale și pe notele contabile
        expenses = self.sudo()
        deductions = expenses.search(
            [
                ("id", "!=", self._origin.id),
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("state", "=", "advance"),
                ("advance", ">", 0),
            ],
            order="date_advance, id",
        )
        currency = expenses.employee_balance_currency_id
        balance = expenses.employee_balance
        return deductions, balance if currency and currency.compare_amounts(balance, 0.0) > 0 else 0.0

    def _get_unjustified_advance_info(self):
        self.ensure_one()
        deductions, balance = self._get_unjustified_advances()
        info = [deduction._deduction_label() for deduction in deductions]
        if balance:
            info.append(
                self.env._(
                    "balance on 542: %(amount)s",
                    amount=self.sudo().employee_balance_currency_id.format(balance),
                )
            )
        return ", ".join(info)

    @api.depends("employee_id", "company_id", "expense_journal_id", "state", "advance", "no_payment_moves")
    def _compute_unjustified_advance_info(self):
        for expenses in self:
            if (
                expenses.state == "draft"
                and expenses.employee_id
                and expenses.advance > 0
                and not expenses.no_payment_moves
            ):
                expenses.unjustified_advance_info = expenses._get_unjustified_advance_info()
            else:
                expenses.unjustified_advance_info = False

    def _check_unjustified_advance(self):
        """Art. 30: no new advance before the previous one is justified, except for the cases it allows."""
        self.ensure_one()
        if self.advance <= 0:
            return
        info = self._get_unjustified_advance_info()
        if not info:
            return
        employee = self.employee_id.name
        if self.art30_exception:
            if not self.art30_exception_reason:
                raise UserError(
                    self.env._(
                        "Fill in the reason of the exception (Decree 209/1976 art. 30) for the new advance of "
                        "%(employee)s.",
                        employee=employee,
                    )
                )
            body = self.env._(
                "Advance given as an exception (Decree 209/1976 art. 30), with a previous advance not justified "
                "(%(info)s). Reason: %(reason)s",
                info=info,
                reason=self.art30_exception_reason,
            )
        elif self.company_id.expenses_unjustified_advance_policy == "block":
            raise UserError(
                self.env._(
                    "%(employee)s did not justify the previous advance (%(info)s), so a new advance cannot be "
                    "given (Decree 209/1976 art. 30). Settle the previous advance first or, in the cases allowed "
                    "by law, check the exception and fill in its reason.",
                    employee=employee,
                    info=info,
                )
            )
        else:
            body = self.env._(
                "Advance given although %(employee)s did not justify the previous advance (%(info)s).",
                employee=employee,
                info=info,
            )
        self.message_post(body=body)

    def _get_deadline_activity_user(self):
        self.ensure_one()
        approver = self.env.ref("deltatech_expenses.group_expenses_approver")
        for user in (self.company_id.expenses_deadline_user_id, self.approved_by_id):
            if user.active and approver in user.all_group_ids and self.company_id in user.company_ids:
                return user
        return self.env["res.users"]

    def _close_deadline_activity(self):
        self.activity_feedback(["deltatech_expenses.mail_activity_type_advance_deadline"])

    @api.model
    def _cron_advance_deadline(self):
        """One activity for each advance whose deadline passed; a new one only if the deadline is changed."""
        advances = self.search([("state", "=", "advance"), ("advance_type", "!=", False)])
        # sărbătorile legale pot fi completate în programul de lucru după acordarea avansului
        advances._compute_date_justify_deadline()
        for expenses in advances.filtered("justify_overdue"):
            deadline = expenses.date_justify_deadline
            if expenses.justify_reminder_deadline == deadline:
                continue
            user = expenses._get_deadline_activity_user()
            if not user:
                continue
            translated = expenses.with_context(lang=user.lang)
            translated.activity_schedule(
                "deltatech_expenses.mail_activity_type_advance_deadline",
                user_id=user.id,
                summary=translated.env._(
                    "Advance not justified by %(employee)s, deadline %(date)s",
                    employee=expenses.employee_id.name,
                    date=format_date(translated.env, deadline),
                ),
            )
            expenses.justify_reminder_deadline = deadline
