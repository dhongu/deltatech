# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import datetime, time, timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.tools import SQL

LEADERS = 8
LATEST = 12
# a long confirmation is committed well after the date it writes on the order
LATE_COMMIT = timedelta(minutes=10)
WALL_GROUP = "sales_team.group_sale_salesman_all_leads"


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _action_confirm(self):
        res = super()._action_confirm()
        self._signal_live_wall()
        return res

    def _action_cancel(self):
        confirmed = self.filtered(lambda order: order.state in self._live_wall_states())
        res = super()._action_cancel()
        confirmed._signal_live_wall()
        return res

    def _signal_live_wall(self):
        """Tell the open walls to read the figures again. No sales data travels with the signal."""
        group = self.env.ref(WALL_GROUP, raise_if_not_found=False)
        if group:
            for company in self.company_id:
                group.sudo()._bus_send("deltatech_sale_live_wall/changed", {"company_id": company.id})

    @api.model
    def _live_wall_states(self):
        return self.env["sale.report"]._get_done_states()

    @api.model
    def _live_wall_periods(self, period):
        """Bounds of the period and of the one before it, as naive datetimes in the user's time zone.

        :return: start, previous start, previous moment equal to now, number of buckets of each period
        """
        now = fields.Datetime.context_timestamp(self, fields.Datetime.now()).replace(tzinfo=None)
        start = datetime.combine(now.date(), time.min)
        if period == "today":
            previous = start - timedelta(days=1)
            buckets, previous_buckets = 24, 24
        elif period == "week":
            start -= timedelta(days=start.weekday())
            previous = start - timedelta(days=7)
            buckets, previous_buckets = 7, 7
        else:
            start = start.replace(day=1)
            previous = start - relativedelta(months=1)
            buckets = (start + relativedelta(months=1) - start).days
            previous_buckets = (start - previous).days
        # the 31st has no equal in a shorter month: compare with the whole of it
        same_moment = min(previous + (now - start), start)
        return now, start, previous, same_moment, buckets, previous_buckets

    @api.model
    @api.readonly
    def get_live_wall_data(self, period="month", since=None):
        """Figures of the Live Wall, on the orders the user can read, in the active company.

        :param since: moment of the previous reading; every order confirmed after it is in ``latest``
        """
        company = self.env.company
        now, start, previous, same_moment, buckets, previous_buckets = self._live_wall_periods(period)
        rows = self._live_wall_rows(period, start, previous, same_moment)

        current, before = [0.0] * buckets, [0.0] * previous_buckets
        total = count = previous_total = today_total = today_count = 0
        by_user = {}
        position = now.hour if period == "today" else (now.date() - start.date()).days
        for is_current, bucket, user_id, orders, amount, amount_same_moment in rows:
            if not is_current:
                before[bucket] += amount
                previous_total += amount_same_moment
                continue
            current[bucket] += amount
            total += amount
            count += orders
            if period == "today" or bucket == position:
                today_total += amount
                today_count += orders
            if user_id:
                leader = by_user.setdefault(user_id, {"id": user_id, "amount": 0.0, "count": 0})
                leader["amount"] += amount
                leader["count"] += orders

        leaders = sorted(by_user.values(), key=lambda leader: (-leader["amount"], leader["id"]))[:LEADERS]
        # a salesperson of another company is hidden by the rules of the users, not their sales
        users = self.env["res.users"].sudo().browse([leader["id"] for leader in leaders])
        for leader, user in zip(leaders, users, strict=True):
            leader["name"] = user.name

        return {
            "company": {"id": company.id, "name": company.name},
            "currency_id": company.currency_id.id,
            "period": period,
            "now": fields.Datetime.to_string(fields.Datetime.now()),
            "total": total,
            "count": count,
            "average": total / count if count else 0.0,
            "previous": previous_total,
            "target": company.live_wall_monthly_target if period == "month" else 0.0,
            "today": {"total": today_total, "count": today_count},
            "series": {
                "current": self._live_wall_cumulate(current[: position + 1]),
                "previous": self._live_wall_cumulate(before),
                "size": max(buckets, previous_buckets),
            },
            "leaders": leaders,
            "latest": self._live_wall_latest(since),
        }

    @api.model
    def _live_wall_cumulate(self, values):
        result, running = [], 0.0
        for value in values:
            running += value
            result.append(running)
        return result

    @api.model
    def _live_wall_domain(self):
        return [
            ("company_id", "=", self.env.company.id),
            ("state", "in", self._live_wall_states()),
            ("date_order", "<=", fields.Datetime.now()),
        ]

    @api.model
    def _live_wall_rows(self, period, start, previous, same_moment):
        """Orders added up by period, bucket and salesperson, in the currency of the company."""
        self.flush_model(["amount_untaxed", "currency_rate", "date_order", "user_id"])
        # a day of margin: the exact limit is set below, in the time zone of the user
        domain = self._live_wall_domain() + [("date_order", ">=", previous - timedelta(days=1))]
        orders = self._search(domain)
        local = SQL("timezone(%s, timezone('UTC', so.date_order))", str(self.env.tz))
        is_current = SQL("%s >= %s", local, start)
        amount = SQL("so.amount_untaxed / COALESCE(NULLIF(so.currency_rate, 0), 1)")
        if period == "today":
            bucket = SQL("EXTRACT(HOUR FROM %s)::int", local)
        else:
            bucket = SQL(
                "%s::date - CASE WHEN %s THEN %s ELSE %s END", local, is_current, start.date(), previous.date()
            )
        return self.env.execute_query(
            SQL(
                """
                SELECT %(is_current)s, %(bucket)s, so.user_id, COUNT(*),
                       COALESCE(SUM(%(amount)s), 0)::float,
                       COALESCE(SUM(%(amount)s) FILTER (WHERE %(local)s < %(same_moment)s), 0)::float
                  FROM sale_order so
                 WHERE so.id IN %(orders)s AND %(local)s >= %(previous)s
                 GROUP BY 1, 2, 3
                """,
                is_current=is_current,
                bucket=bucket,
                amount=amount,
                local=local,
                same_moment=same_moment,
                previous=previous,
                orders=orders.subselect(),
            )
        )

    @api.model
    def _live_wall_latest(self, since=None):
        """The last confirmed orders. The customer is left out on purpose: visitors can see the TV."""
        domain, order = self._live_wall_domain(), "date_order desc, id desc"
        orders = self.search(domain, order=order, limit=LATEST)
        if since and len(orders) == LATEST:
            # both start with the newest order, so the longer one contains the other
            since = fields.Datetime.to_datetime(since) - LATE_COMMIT
            orders = max(orders, self.search(domain + [("date_order", ">=", since)], order=order), key=len)
        return [
            {
                "id": order.id,
                "name": order.name,
                "date": fields.Datetime.to_string(order.date_order),
                "user_id": order.user_id.id,
                "user_name": order.user_id.sudo().name or "",
                "amount": order.amount_untaxed / (order.currency_rate or 1.0),
            }
            for order in orders
        ]
