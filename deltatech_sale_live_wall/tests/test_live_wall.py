# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import json
from datetime import datetime

from freezegun import freeze_time

from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged

NOW = "2026-03-18 10:00:00"  # a Wednesday


@tagged("post_install", "-at_install")
class TestLiveWall(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create({"name": "Live Wall Company"})
        cls.product = cls.env["product.product"].create({"name": "Wall Product", "taxes_id": False})
        cls.partner = cls.env["res.partner"].create({"name": "Secret Customer"})

        def new_user(login, group):
            return new_test_user(
                cls.env,
                login=login,
                groups=group,
                company_id=cls.company.id,
                company_ids=[Command.set(cls.company.ids)],
                tz="Europe/Bucharest",
            )

        cls.ana = new_user("wall_ana", "sales_team.group_sale_salesman")
        cls.dan = new_user("wall_dan", "sales_team.group_sale_salesman")
        cls.tv = new_user("wall_tv", "sales_team.group_sale_salesman_all_leads")

    def _order(self, user, amount, date=NOW, confirm=True, **values):
        order = self.env["sale.order"].create(
            {
                "company_id": self.company.id,
                "partner_id": self.partner.id,
                "user_id": user.id if user else False,
                "order_line": [
                    Command.create({"product_id": self.product.id, "product_uom_qty": 1, "price_unit": amount})
                ],
                **values,
            }
        )
        if confirm:
            order.action_confirm()
        order.date_order = date
        return order

    def _data(self, period="month", user=None):
        return self.env["sale.order"].with_user(user or self.tv).get_live_wall_data(period)

    @freeze_time(NOW)
    def test_figures(self):
        """CA1: confirmed orders only, untaxed, by period, in the time zone of the user."""
        self._order(self.ana, 100)
        self._order(self.dan, 300, "2026-03-16 08:00:00")
        self._order(self.dan, 50, "2026-03-02 08:00:00")
        # 28 February 22:30 UTC is already 1 March in Bucharest
        self._order(self.ana, 10, "2026-02-28 22:30:00")
        self._order(self.ana, 5000, confirm=False)
        self._order(self.ana, 7000)._action_cancel()

        month = self._data()
        self.assertEqual((month["total"], month["count"], month["average"]), (460, 4, 115))
        self.assertEqual(month["today"], {"total": 100, "count": 1})
        self.assertEqual(month["currency_id"], self.company.currency_id.id)
        self.assertEqual(len(month["series"]["current"]), 18, "One value for each day until today")
        self.assertEqual((month["series"]["current"][0], month["series"]["current"][-1]), (10, 460))
        self.assertEqual(self._data("week")["total"], 400)
        self.assertEqual(self._data("today")["total"], 100)

    @freeze_time(NOW)
    def test_other_currency(self):
        """CA1: an order in another currency counts at its own rate."""
        currency = self.env["res.currency"].create(
            {
                "name": "WLL",
                "symbol": "W",
                "rate_ids": [Command.create({"name": "2020-01-01", "rate": 4, "company_id": self.company.id})],
            }
        )
        pricelist = self.env["product.pricelist"].create(
            {"name": "Wall", "currency_id": currency.id, "company_id": self.company.id}
        )
        order = self._order(self.ana, 400, pricelist_id=pricelist.id)
        self.assertEqual(order.currency_id, currency)
        data = self._data()
        self.assertAlmostEqual(data["total"], 400 / order.currency_rate)
        self.assertAlmostEqual(data["latest"][0]["amount"], data["total"])
        self.assertNotAlmostEqual(data["total"], 400)

    @freeze_time(NOW)
    def test_same_moment(self):
        """CA2: the previous period counts until the same moment, the curve shows all of it."""
        self._order(self.ana, 200, "2026-02-10 08:00:00")
        self._order(self.ana, 900, "2026-02-25 08:00:00")
        self._order(self.ana, 30, "2026-03-17 08:00:00")
        self._order(self.ana, 70, "2026-03-17 15:00:00")
        month = self._data()
        self.assertEqual(month["previous"], 200)
        self.assertEqual(month["series"]["previous"][-1], 1100)
        self.assertEqual(self._data("today")["previous"], 30)

    def test_same_moment_in_a_shorter_month(self):
        """CA2: on the 31st the shorter month before is compared as a whole."""
        with freeze_time("2026-03-31 12:00:00"):
            now, start, previous, same_moment, *_buckets = self.env["sale.order"]._live_wall_periods("month")
        self.assertEqual(same_moment, start)
        self.assertEqual(previous, datetime(2026, 2, 1))
        self.assertGreater(now, start)

    @freeze_time(NOW)
    def test_leaderboard(self):
        """CA3: the best salesperson first; orders without a salesperson have no row."""
        self._order(self.ana, 100)
        self._order(self.dan, 80)
        self._order(self.dan, 90)
        self._order(None, 1000)
        data = self._data()
        self.assertEqual([leader["id"] for leader in data["leaders"]], [self.dan.id, self.ana.id])
        self.assertEqual(data["leaders"][0]["amount"], 170)
        self.assertEqual(data["leaders"][0]["count"], 2)
        self.assertEqual(data["leaders"][0]["name"], self.dan.name)
        self.assertEqual(data["total"], 1270)

    @freeze_time(NOW)
    def test_many_orders_at_once(self):
        """CA4: all the orders confirmed since the previous reading arrive, however many."""
        self._order(self.ana, 5, "2026-03-18 08:00:00")
        for _index in range(15):
            self._order(self.ana, 10)
        data = self.env["sale.order"].with_user(self.tv).get_live_wall_data("month", "2026-03-18 09:59:00")
        self.assertEqual([order["amount"] for order in data["latest"]], [10] * 15)
        self.assertEqual(len(self._data()["latest"]), 12, "Without a previous reading, only the last ones")

    def _signals(self):
        values = self.env.cr.precommit.data.get("bus.bus.values", [])
        messages = [json.loads(value["message"]) for value in values]
        return [message for message in messages if message["type"] == "deltatech_sale_live_wall/changed"]

    def test_signal(self):
        """CA5: confirming and cancelling signal the walls, without any sales data."""
        order = self._order(self.ana, 100, confirm=False)
        before = len(self._signals())
        order.action_confirm()
        self.assertEqual(len(self._signals()), before + 1)
        self.assertEqual(self._signals()[-1]["payload"], {"company_id": self.company.id})
        order._action_cancel()
        self.assertEqual(len(self._signals()), before + 2)
        self._order(self.ana, 100, confirm=False)._action_cancel()
        self.assertEqual(len(self._signals()), before + 2, "A cancelled quotation changes nothing on the wall")

    @freeze_time(NOW)
    def test_access(self):
        """CA6: the wall shows only the orders the user can read."""
        self._order(self.ana, 100)
        self._order(self.dan, 300)
        self.assertEqual(self._data(user=self.tv)["total"], 400)
        own = self._data(user=self.ana)
        self.assertEqual(own["total"], 100)
        self.assertEqual({order["user_id"] for order in own["latest"]}, {self.ana.id})

    @freeze_time(NOW)
    def test_target(self):
        """CA7: the target of the company, on the month only."""
        self.assertFalse(self._data()["target"])
        self.env["res.config.settings"].with_company(self.company).create({"live_wall_monthly_target": 5000}).execute()
        self.assertEqual(self._data()["target"], 5000)
        self.assertFalse(self._data("week")["target"])

    @freeze_time(NOW)
    def test_no_customer(self):
        """CA8: the customer does not reach the wall."""
        self._order(self.ana, 100)
        self.assertNotIn(self.partner.name, json.dumps(self._data()))
