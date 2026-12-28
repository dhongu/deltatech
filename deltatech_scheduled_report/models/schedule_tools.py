# © 2026 Terrabit
# See README.rst file on addons root folder for license details

"""Dates of the schedule and of the relative periods, without any Odoo record."""

import calendar
from datetime import datetime, time, timedelta

import pytz

CRON_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
# 29 februarie revine după cel mult 8 ani (1896-1904, 2096-2104)
MAX_DAYS = 366 * 8 + 1


def parse_cron(expression):
    """The 5 sets of values of a cron expression: minutes, hours, days, months, weekdays (0 = Sunday)."""
    parts = (expression or "").split()
    if len(parts) != 5:
        raise ValueError("5 fields expected")
    result = []
    for part, (low, high) in zip(parts, CRON_RANGES, strict=True):
        values = set()
        for item in part.split(","):
            item, _sep, step = item.partition("/")
            step = int(step) if _sep else 1
            if item == "*":
                start, end = low, high
            elif "-" in item:
                start, end = (int(value) for value in item.split("-"))
            else:
                start = int(item)
                end = high if _sep else start
            if step < 1 or not low <= start <= end <= high:
                raise ValueError(f"{part} is not between {low} and {high}")
            values.update(range(start, end + 1, step))
        result.append(values)
    result[4] = {value % 7 for value in result[4]}
    # ca în cron: când și ziua lunii și ziua săptămânii sunt restrânse, ajunge să se potrivească una
    result.append((parts[2].startswith("*"), parts[4].startswith("*")))
    return result


def cron_matcher(expression):
    """(function telling if a day matches, sorted list of times) for a cron expression."""
    minutes, hours, days, months, weekdays, (any_day, any_weekday) = parse_cron(expression)

    def match(day):
        if day.month not in months:
            return False
        in_days, in_weekdays = day.day in days, day.isoweekday() % 7 in weekdays
        if any_day or any_weekday:
            return in_days and in_weekdays
        return in_days or in_weekdays

    return match, [time(hour, minute) for hour in sorted(hours) for minute in sorted(minutes)]


def month_day_matcher(month_day):
    """Matches a day of the month, or the last one in the shorter months."""
    return lambda day: day.day == min(month_day, calendar.monthrange(day.year, day.month)[1])


def to_utc(day, hour, tz):
    """Naive UTC datetime of a local time; a time skipped by the daylight saving change is moved after it."""
    return tz.normalize(tz.localize(datetime.combine(day, hour))).astimezone(pytz.utc).replace(tzinfo=None)


def next_occurrence(match, times, after, tz):
    """First naive UTC datetime after `after` whose local day matches; None if there is none."""
    day = pytz.utc.localize(after).astimezone(tz).date()
    for _i in range(MAX_DAYS):
        if match(day):
            for hour in times:
                candidate = to_utc(day, hour, tz)
                if candidate > after:
                    return candidate
        day += timedelta(days=1)
    return None


def period_range(period, today, week_start=1):
    """(first day, day after the last one) of a relative period; None means no limit."""
    day = timedelta(days=1)
    week = today - timedelta(days=(today.isoweekday() - week_start) % 7)
    month = today.replace(day=1)
    next_month = (month + timedelta(days=32)).replace(day=1)
    return {
        "today": (today, today + day),
        "yesterday": (today - day, today),
        "this_week": (week, week + 7 * day),
        "last_week": (week - 7 * day, week),
        "this_month": (month, next_month),
        "last_month": ((month - day).replace(day=1), month),
        "last_30_days": (today - 29 * day, today + day),
        "next_7_days": (today, today + 7 * day),
        "overdue": (None, today),
    }[period]
