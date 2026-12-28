# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import io
from unittest.mock import patch

import openpyxl
from freezegun import freeze_time

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged

from ..models import scheduled_report_table
from .common import ScheduledReportCase


@tagged("post_install", "-at_install")
class TestContent(ScheduledReportCase):
    def _sheet(self, report=None):
        report = (report or self.report).sudo()._with_rights_of(self.author)
        return openpyxl.load_workbook(io.BytesIO(report._render_xlsx(report._get_table()))).active

    def test_table(self):
        table = self._table()
        self.assertEqual(self._names(table), ["=1+1", "Beta <b>", "Gamma"])
        self.assertAlmostEqual(table["totals"][2]["value"], 17.5)
        self.assertIsNone(table["totals"][0])

    def test_groups(self):
        self.report.group_field = "city"
        table = self._table()
        self.assertEqual([(g["label"], g["count"]) for g in table["groups"]], [("Cluj", 1), ("Iasi", 2)])
        self.assertAlmostEqual(table["groups"][1]["totals"][2]["value"], 12)

    def test_group_by_month(self):
        self.report.write({"group_field": "create_date", "group_interval": "month"})
        self.assertEqual(len(self._table()["groups"]), 1)

    def test_html(self):
        report = self.report.sudo()._with_rights_of(self.author)
        html = str(report._render_table(report._get_table()))
        self.assertIn("Beta &lt;b&gt;", html)
        self.assertIn(f"/odoo/res.partner/{self.partners[0].id}", html)
        self.assertNotIn("/odoo/", str(report._render_table(report._get_table(), links=False)))

    def test_html_limit(self):
        report = self.report.sudo()._with_rights_of(self.author)
        with patch.object(scheduled_report_table.ScheduledReport._limit_table, "__defaults__", (2,)):
            html = str(report._render_table(report._get_table()))
        self.assertIn("Beta", html)
        self.assertNotIn("Gamma", html)

    def test_xlsx(self):
        self.report.group_field = "city"
        sheet = self._sheet()
        rows = list(sheet.iter_rows())
        self.assertEqual(rows[1][0].value, "Cluj (1)")
        self.assertTrue(rows[1][0].font.bold)
        self.assertAlmostEqual(rows[-1][2].value, 17.5)
        formula = next(row[0] for row in rows if row[0].value == "=1+1")
        self.assertEqual(formula.data_type, "s", "The text is not a formula")

    def test_xlsx_dates(self):
        self.report.column_ids = [Command.clear(), Command.create({"field_name": "create_date"})]
        self.assertTrue(self._sheet().cell(2, 1).is_date)

    def test_pdf_template(self):
        """The header shows the company of the "Run As" user and the table has no links."""
        company = self.env["res.company"].create({"name": "Second company"})
        self.agent.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        self.report.company_id = False
        report = self.report.sudo()._with_rights_of(self.agent)
        content, _type = (
            report.env["ir.actions.report"]
            .sudo()
            ._render_qweb_html(
                "deltatech_scheduled_report.action_report_scheduled_report",
                report.ids,
                data={"table": report._get_table()},
            )
        )
        html = content.decode()
        self.assertIn("Beta &lt;b&gt;", html)
        self.assertNotIn("/odoo/res.partner/", html)
        self.assertIn(self.author.company_id.name, html)
        self.assertNotIn(company.name, html)

    def test_pdf(self):
        engine = self.env["ir.actions.report"]._get_pdf_engine()
        if self.env["ir.actions.report"].get_pdf_engine_state(engine) == "install":
            self.skipTest("There is no PDF engine on this system")
        report = self.report.sudo()._with_rights_of(self.author).with_context(force_report_rendering=True)
        with self.allow_pdf_render():
            content = report._render_pdf(report._get_table())
        self.assertTrue(content.startswith(b"%PDF"))

    def test_period_on_datetime(self):
        """The day is the one of the recipient: 23:30 UTC is already the next day in Bucharest."""
        self.env.cr.execute(
            "UPDATE res_partner SET create_date = '2026-12-27 23:30' WHERE id = %s", [self.partners[0].id]
        )
        self.env.cr.execute(
            "UPDATE res_partner SET create_date = '2026-12-27 12:00' WHERE id IN %s", [tuple(self.partners[1:].ids)]
        )
        self.env.invalidate_all()
        self.report.write({"date_field": "create_date", "period": "today"})
        with freeze_time("2026-12-28 10:00"):
            self.assertEqual(self._names(self._table()), ["=1+1"])

    def test_row_limit(self):
        with patch.object(scheduled_report_table, "MAX_ROWS", 2), self.assertRaises(UserError):
            self._table()

    def test_currencies_are_not_mixed(self):
        if "sale.order" not in self.env:
            self.skipTest("sale is not installed")
        self.author.group_ids += self.env.ref("sales_team.group_sale_salesman_all_leads")
        currencies = self.env.ref("base.EUR") | self.env.ref("base.USD")
        currencies.active = True
        for currency in currencies:
            pricelist = self.env["product.pricelist"].create({"name": currency.name, "currency_id": currency.id})
            self.env["sale.order"].create(
                {
                    "partner_id": self.partners[0].id,
                    "pricelist_id": pricelist.id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": self.env["product.product"].create({"name": "P"}).id,
                                "price_unit": 100,
                                "tax_ids": [Command.clear()],
                            }
                        )
                    ],
                }
            )
        report = self._create_report(
            self.author,
            model="sale.order",
            domain=f"[('partner_id', '=', {self.partners[0].id})]",
            sort_field=False,
            column_ids=[
                Command.create({"field_name": "name"}),
                Command.create({"field_name": "amount_total", "total": True}),
            ],
        )
        total = self._table(report)["totals"][1]
        self.assertIsNone(total["value"])
        self.assertIn("$", total["text"])
        self.assertIn("€", total["text"])
        self.assertIsInstance(self._sheet(report).cell(4, 2).value, str)

    def test_definition(self):
        for vals in (
            {"domain": "[('missing', '=', 1)]"},
            {"domain": "not a domain"},
            {"period": "today"},
            {"group_field": "category_id"},
            {"date_field": "name"},
            {"send_to_responsible": True},
            {"send_to_responsible": True, "responsible_field": "parent_id"},
            {"column_ids": [Command.create({"field_name": "missing"})]},
            {"recipient_emails": "wrong, a@example.com"},
        ):
            with self.subTest(vals=vals), self.assertRaises(ValidationError):
                self.report.write(vals)

    def test_default_columns(self):
        report = self._create_report(self.author, column_ids=[])
        names = report.column_ids.mapped("field_name")
        self.assertIn("email", names)
        self.assertNotIn("activity_ids", names)
        self.assertTrue(all(report.column_ids.mapped("field_label")))

    def test_import_favorite(self):
        favorite = (
            self.env["ir.filters"]
            .with_user(self.author)
            .create(
                {
                    "name": "My favorite",
                    "model_id": "res.partner",
                    "domain": "[('user_id', '=', uid)]",
                    "context": "{'group_by': ['create_date:year', 'city']}",
                    "sort": '["name desc"]',
                    "user_ids": [Command.link(self.author.id)],
                }
            )
        )
        with Form(self.env["scheduled.report"].with_user(self.author)) as form:
            form.import_filter_id = favorite
        report = form.record
        self.assertEqual(report.model, "res.partner")
        self.assertEqual((report.group_field, report.group_interval), ("create_date", "year"))
        self.assertEqual((report.sort_field, report.sort_desc), ("name", True))
        self.assertTrue(report.column_ids)
        self.assertEqual(len(report.column_ids), len(set(report.column_ids.mapped("field_name"))))
        table = self._table(report)
        self.assertEqual(table["count"], 2, "uid is the user who receives the report")
