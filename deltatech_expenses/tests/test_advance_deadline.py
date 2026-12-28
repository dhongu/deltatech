# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from datetime import date, datetime, timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import Form, new_test_user, tagged

from .common import ExpensesCommon


@tagged("post_install", "-at_install")
class TestAdvanceDeadline(ExpensesCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["resource.calendar.leaves"].search([("resource_id", "=", False)]).unlink()
        cls.approver = new_test_user(
            cls.env,
            login="expenses_approver",
            groups="base.group_user,deltatech_expenses.group_expenses_approver",
            company_id=cls.company.id,
        )
        cls.accountant = new_test_user(
            cls.env,
            login="expenses_accountant",
            groups="base.group_user,deltatech_expenses.group_expenses_accounting",
            company_id=cls.company.id,
        )
        cls.activity_type = cls.env.ref("deltatech_expenses.mail_activity_type_advance_deadline")

    def _deduction(self, **vals):
        return self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
                **vals,
            }
        )

    def _overdue(self, **vals):
        return self._deduction(date_advance=fields.Date.today() - timedelta(days=30), **vals)

    def _activities(self, deduction):
        return deduction.activity_ids.filtered(lambda a: a.activity_type_id == self.activity_type)

    # --- termenul (art. 29) ---

    def test_local_deadline_four_working_days_from_the_advance(self):
        monday = self._deduction(date_advance=date(2026, 3, 2))
        self.assertEqual(monday.advance_type, "local")
        self.assertEqual(monday.date_justify_deadline, date(2026, 3, 6))
        thursday = self._deduction(date_advance=date(2026, 3, 5))
        self.assertEqual(thursday.date_justify_deadline, date(2026, 3, 11))

    def test_travel_deadline_three_working_days_from_the_return(self):
        deduction = self._deduction(date_advance=date(2026, 3, 2), advance_type="travel")
        self.assertFalse(deduction.date_justify_deadline)
        deduction.date_return = date(2026, 3, 6)
        self.assertEqual(deduction.date_justify_deadline, date(2026, 3, 11))

    def test_protocol_deadline_four_working_days_from_the_end(self):
        deduction = self._deduction(
            date_advance=date(2026, 3, 2), advance_type="protocol", date_return=date(2026, 3, 6)
        )
        self.assertEqual(deduction.date_justify_deadline, date(2026, 3, 12))

    def test_public_holiday_is_not_a_working_day(self):
        calendar = self.company.resource_calendar_id
        self.company.tz = "Europe/Bucharest"
        # ziua de 9 martie, ora României, salvată în UTC
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Holiday",
                "calendar_id": calendar.id,
                "company_id": self.company.id,
                "date_from": datetime(2026, 3, 8, 22, 0, 0),
                "date_to": datetime(2026, 3, 9, 21, 59, 59),
            }
        )
        deduction = self._deduction(date_advance=date(2026, 3, 5))
        self.assertEqual(deduction.date_justify_deadline, date(2026, 3, 12))

    def test_employee_leave_is_not_a_public_holiday(self):
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Employee leave",
                "resource_id": self.employee.resource_id.id,
                "calendar_id": self.company.resource_calendar_id.id,
                "date_from": datetime(2026, 3, 3, 0, 0, 0),
                "date_to": datetime(2026, 3, 4, 23, 0, 0),
            }
        )
        self.assertEqual(self._deduction(date_advance=date(2026, 3, 2)).date_justify_deadline, date(2026, 3, 6))

    def test_travel_order_sets_the_travel_type(self):
        self.assertEqual(self._deduction(travel_order="OD 1").advance_type, "travel")

    def test_no_deadline_without_advance(self):
        self.assertFalse(self._deduction(advance=0.0).date_justify_deadline)
        self.cash_journal.expenses_no_payment_moves = True
        self.assertFalse(self._deduction().date_justify_deadline)

    def test_overdue_only_while_the_advance_is_open(self):
        deduction = self._overdue()
        self.assertFalse(deduction.justify_overdue)
        deduction.validate_advance()
        self.assertTrue(deduction.justify_overdue)
        domain = [("state", "=", "advance"), ("date_justify_deadline", "<", "today")]
        self.assertIn(deduction, deduction.search(domain))
        deduction.validate_expenses()
        self.assertFalse(deduction.justify_overdue)
        self.assertNotIn(deduction, deduction.search(domain))

    def test_return_date_can_be_filled_in_after_the_advance(self):
        deduction = self._deduction(advance_type="travel")
        deduction.validate_advance()
        deduction.with_user(self.approver).date_return = date(2026, 3, 6)
        self.assertEqual(deduction.date_justify_deadline, date(2026, 3, 11))

    # --- activitatea ---

    def test_cron_creates_one_activity_and_settlement_closes_it(self):
        deduction = self._overdue()
        deduction.with_user(self.approver).validate_advance()
        in_time = self._deduction(employee_id=self.env["hr.employee"].create({"name": "Angajat Z"}).id)
        in_time.validate_advance()
        cron = self.env["deltatech.expenses.deduction"]._cron_advance_deadline
        cron()
        cron()
        self.assertEqual(self._activities(deduction).user_id, self.approver)
        self.assertEqual(len(self._activities(deduction)), 1)
        self.assertFalse(self._activities(in_time))
        # activitatea închisă fără decontare nu se recreează zilnic
        self._activities(deduction).action_feedback()
        cron()
        self.assertFalse(self._activities(deduction))
        # termen nou, depășit și el: o activitate nouă, închisă la decontare
        deduction.date_advance += timedelta(days=7)
        cron()
        self.assertEqual(len(self._activities(deduction)), 1)
        deduction.validate_expenses()
        self.assertFalse(self._activities(deduction))

    def test_cron_reminds_again_after_the_report_is_invalidated(self):
        deduction = self._overdue()
        deduction.with_user(self.approver).validate_advance()
        deduction._cron_advance_deadline()
        self.assertEqual(len(self._activities(deduction)), 1)
        deadline = deduction.date_justify_deadline
        deduction.validate_expenses()
        self.assertFalse(self._activities(deduction))
        deduction.invalidate_expenses()
        deduction.with_user(self.approver).validate_advance()
        self.assertEqual(deduction.date_justify_deadline, deadline)
        deduction._cron_advance_deadline()
        self.assertEqual(len(self._activities(deduction)), 1)

    def test_cron_activity_goes_to_the_responsible_of_the_company(self):
        self.company.expenses_deadline_user_id = self.accountant
        deduction = self._overdue()
        deduction.with_user(self.approver).validate_advance()
        deduction._cron_advance_deadline()
        self.assertEqual(self._activities(deduction).user_id, self.accountant)

    def test_cron_counts_holidays_added_later(self):
        deduction = self._overdue()
        deduction.validate_advance()
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Long holiday",
                "company_id": self.company.id,
                "date_from": datetime.combine(deduction.date_advance, datetime.min.time()),
                "date_to": datetime.combine(fields.Date.today() + timedelta(days=2), datetime.min.time()),
            }
        )
        deduction._cron_advance_deadline()
        self.assertFalse(deduction.justify_overdue)
        self.assertFalse(self._activities(deduction))

    def test_holidays_are_searched_once_for_all_the_advances(self):
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Holiday",
                "company_id": self.company.id,
                "date_from": datetime(2026, 3, 8, 22, 0, 0),
                "date_to": datetime(2026, 3, 9, 21, 59, 59),
            }
        )
        starts = [date(2026, 3, 5), date(2026, 3, 5), date(2026, 6, 1)]
        deductions = self.env["deltatech.expenses.deduction"].union(
            [self._deduction(date_advance=start) for start in starts]
        )
        leaves_class = self.env.registry["resource.calendar.leaves"]
        with patch.object(leaves_class, "search", autospec=True, side_effect=leaves_class.search) as search:
            deductions._compute_date_justify_deadline()
        self.assertEqual(search.call_count, 1)
        self.assertEqual(
            deductions.mapped("date_justify_deadline"), [date(2026, 3, 12), date(2026, 3, 12), date(2026, 6, 5)]
        )

    # --- avans nou peste unul nejustificat (art. 30) ---

    def test_warning_does_not_stop_the_new_advance(self):
        first = self._deduction()
        first.validate_advance()
        second = self._deduction()
        self.assertIn(first.number, second.unjustified_advance_info)
        second.with_user(self.approver).validate_advance()
        self.assertEqual(second.state, "advance")
        self.assertIn(first.number, second.message_ids[0].body + second.message_ids[1].body)

    def test_block_refuses_the_new_advance(self):
        self.company.expenses_unjustified_advance_policy = "block"
        first = self._deduction()
        first.with_user(self.approver).validate_advance()
        second = self._deduction()
        with self.assertRaisesRegex(UserError, "art. 30"):
            second.with_user(self.approver).validate_advance()
        self.assertEqual(second.state, "draft")
        first.validate_expenses()
        second.invalidate_recordset()
        self.assertFalse(second.unjustified_advance_info)
        second.with_user(self.approver).validate_advance()
        self.assertEqual(second.state, "advance")

    def test_block_counts_the_balance_on_542(self):
        self.company.expenses_unjustified_advance_policy = "block"
        self.env["account.move"].create(
            {
                "journal_id": self.adv_journal.id,
                "line_ids": [
                    (0, 0, {"account_id": self.acc_542.id, "partner_id": self.employee_partner.id, "debit": 50.0}),
                    (0, 0, {"account_id": self.acc_cash.id, "credit": 50.0}),
                ],
            }
        ).action_post()
        deduction = self._deduction()
        self.assertTrue(deduction.unjustified_advance_info)
        with self.assertRaises(UserError):
            deduction.validate_advance()

    def test_exception_needs_a_reason(self):
        self.company.expenses_unjustified_advance_policy = "block"
        self._deduction().validate_advance()
        second = self._deduction(art30_exception=True)
        with self.assertRaisesRegex(UserError, "reason"):
            second.validate_advance()
        second.art30_exception_reason = "Prelungire delegație"
        second.validate_advance()
        self.assertEqual(second.state, "advance")
        self.assertTrue(second.message_ids.filtered(lambda m: "Prelungire delegație" in (m.body or "")))
        with self.assertRaises(UserError):
            second.with_user(self.accountant).art30_exception_reason = "Alt motiv"

    def test_two_advances_validated_together(self):
        self.company.expenses_unjustified_advance_policy = "block"
        with self.assertRaises(UserError):
            (self._deduction() | self._deduction()).validate_advance()

    def test_other_employee_is_not_affected(self):
        self.company.expenses_unjustified_advance_policy = "block"
        self._deduction().validate_advance()
        other = self._deduction(employee_id=self.env["hr.employee"].create({"name": "Angajat Z"}).id)
        other.validate_advance()
        self.assertEqual(other.state, "advance")

    # --- interfața ---

    def test_form_and_settings(self):
        self._deduction().validate_advance()
        with Form(self._deduction()) as form:
            self.assertTrue(form.unjustified_advance_info)
            form.art30_exception = True
            form.art30_exception_reason = "Bilet cu loc rezervat"
            form.advance_type = "travel"
            form.date_return = date(2026, 3, 6)
            self.assertEqual(form.date_justify_deadline, date(2026, 3, 11))
        with Form(self.env["res.config.settings"]) as settings:
            settings.expenses_unjustified_advance_policy = "block"
            settings.expenses_deadline_user_id = self.accountant
        settings.record.execute()
        self.assertEqual(self.company.expenses_unjustified_advance_policy, "block")
        self.assertEqual(self.company.expenses_deadline_user_id, self.accountant)
