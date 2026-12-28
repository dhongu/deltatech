# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import date, datetime

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from ..models import schedule_tools
from .common import ScheduledReportCase


@tagged("post_install", "-at_install")
class TestSchedule(ScheduledReportCase):
    def _next(self, after, **vals):
        self.report.write(vals)
        return self.report._get_next_run(datetime.fromisoformat(after))

    def test_frequencies(self):
        """Local 08:00 is 06:00 UTC in winter and 05:00 UTC in summer."""
        # 2026-12-28 e luni
        self.assertEqual(self._next("2026-12-28 05:00", frequency="daily"), datetime(2026, 12, 28, 6))
        self.assertEqual(self._next("2026-12-28 06:00"), datetime(2026, 12, 29, 6))
        self.assertEqual(self._next("2026-07-01 00:00"), datetime(2026, 7, 1, 5))
        self.assertEqual(self._next("2027-01-01 07:00", frequency="workdays"), datetime(2027, 1, 4, 6))
        self.assertEqual(self._next("2026-12-28 07:00", frequency="weekly", weekday="1"), datetime(2027, 1, 4, 6))
        self.assertEqual(self._next("2027-02-01 07:00", frequency="monthly", month_day=31), datetime(2027, 2, 28, 6))

    def test_day_in_the_timezone_of_the_report(self):
        """00:30 on Monday in Bucharest is still Sunday in UTC."""
        self.assertEqual(
            self._next("2026-12-27 12:00", frequency="weekly", weekday="1", hour=0.5), datetime(2026, 12, 27, 22, 30)
        )

    def test_daylight_saving(self):
        """03:30 does not exist on 2027-03-28: the report is sent an hour later, not skipped."""
        self.assertEqual(self._next("2027-03-28 00:00", frequency="daily", hour=3.5), datetime(2027, 3, 28, 1, 30))

    def test_cron_expression(self):
        self.assertEqual(
            self._next("2027-01-01 12:00", frequency="cron", cron_expression="30 9 * * 1-5"),
            datetime(2027, 1, 4, 7, 30),
        )
        self.assertEqual(self._next("2027-01-04 07:30", cron_expression="*/15 9 * * *"), datetime(2027, 1, 4, 7, 45))
        # ziua lunii sau ziua săptămânii, ca în cron: 7 = duminică
        self.assertEqual(self._next("2027-01-02 12:00", cron_expression="0 8 15 * 7"), datetime(2027, 1, 3, 6))
        self.assertEqual(self._next("2027-01-02 12:00", cron_expression="0 8 29 2 *"), datetime(2028, 2, 29, 6))

    def test_wrong_cron_expression(self):
        for expression in ("", "0 8 * *", "60 8 * * *", "0 8 * * mon", "0 8 30 2 *", "*/0 8 * * *", "0 8 5-1 * *"):
            with self.subTest(expression=expression), self.assertRaises(ValidationError):
                self.report.write({"frequency": "cron", "cron_expression": expression})

    def test_next_run(self):
        self.assertGreater(self.report.next_run, fields.Datetime.now())
        self.report.active = False
        self.assertFalse(self.report.next_run)

    def test_periods(self):
        today = date(2026, 3, 4)  # miercuri
        expected = {
            "today": (date(2026, 3, 4), date(2026, 3, 5)),
            "yesterday": (date(2026, 3, 3), date(2026, 3, 4)),
            "this_week": (date(2026, 3, 2), date(2026, 3, 9)),
            "last_week": (date(2026, 2, 23), date(2026, 3, 2)),
            "this_month": (date(2026, 3, 1), date(2026, 4, 1)),
            "last_month": (date(2026, 2, 1), date(2026, 3, 1)),
            "last_30_days": (date(2026, 2, 3), date(2026, 3, 5)),
            "next_7_days": (date(2026, 3, 4), date(2026, 3, 11)),
            "overdue": (None, date(2026, 3, 4)),
        }
        self.assertEqual(set(expected), {key for key, _label in self.report._fields["period"].selection})
        for period, limits in expected.items():
            with self.subTest(period=period):
                self.assertEqual(schedule_tools.period_range(period, today), limits)
        self.assertEqual(schedule_tools.period_range("this_week", today, 7)[0], date(2026, 3, 1))
