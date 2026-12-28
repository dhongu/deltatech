# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from .common import ScheduledReportCase


@tagged("post_install", "-at_install")
class TestAccess(ScheduledReportCase):
    def test_rows_of_the_recipient(self):
        self._restrict_partners(self.agent)
        self.assertEqual(self._names(self._table(user=self.agent)), ["Gamma"])
        self.assertEqual(len(self._names(self._table())), 3)

    def test_never_superuser(self):
        with self.assertRaises(AccessError):
            self.report.sudo()._get_table()

    def test_forbidden_columns_are_left_out(self):
        field = self.env["res.partner"]._fields["city"]
        with patch.object(field, "groups", "base.group_system"):
            table = self._table(user=self.agent)
            self.assertEqual([column["name"] for column in table["columns"]], ["name", "partner_latitude"])
            self.report.sudo().group_field = "city"
            with self.assertRaises(AccessError):
                self._table(user=self.agent)

    def test_forbidden_model(self):
        report = self._create_report(
            self.env.ref("base.user_admin"),
            model="ir.cron",
            domain="[]",
            sort_field=False,
            column_ids=[Command.create({"field_name": "active"})],
        )
        with self.assertRaises(AccessError):
            self._table(report, self.agent)

    def test_run_as_somebody_else(self):
        """A user cannot receive data through the access rights of somebody else."""
        admin = self.env.ref("base.user_admin")
        with self.assertRaises(AccessError):
            self._create_report(self.author, run_user_id=admin.id)
        with self.assertRaises(AccessError):
            self.report.run_user_id = admin
        self.report.sudo().run_user_id = admin
        report = self.report.with_user(self.author)
        for vals in ({"recipient_emails": "me@example.com"}, {"domain": "[]"}, {"run_user_id": self.author.id}):
            with self.subTest(vals=vals), self.assertRaises(AccessError):
                report.write(vals)
        with self.assertRaises(AccessError):
            report.column_ids[0].field_name = "email"
        with self.assertRaises(AccessError):
            report.column_ids[0].unlink()
        with self.assertRaises(AccessError):
            self.env["scheduled.report.column"].with_user(self.author).create(
                {"report_id": report.id, "field_name": "email"}
            )
        # oprirea raportului rămâne permisă, iar copia rulează cu drepturile celui care o face
        report.active = False
        self.assertEqual(report.copy().run_user_id, self.author)
        self.report.with_user(admin).domain = "[('ref', '=', 'SR'), ('id', '>', 0)]"

    def test_manager_cannot_change_a_report_of_somebody_else(self):
        report = self.report.with_user(self.manager)
        self.assertEqual(report.name, "Test report")
        with self.assertRaises(AccessError):
            report.recipient_emails = "me@example.com"

    def test_superuser_cannot_run(self):
        with self.assertRaises(ValidationError):
            self.report.sudo().run_user_id = self.env.ref("base.user_root")

    def test_own_reports(self):
        reports = self.env["scheduled.report"]
        self.assertNotIn(self.report, reports.with_user(self.other_author).search([]))
        self.assertIn(self.report, reports.with_user(self.manager).search([]))
        with self.assertRaises(AccessError):
            reports.with_user(self.agent).search([])

    def test_company(self):
        company = self.env["res.company"].create({"name": "Second company"})
        self.env.ref("base.user_admin").company_ids += company
        report = self._create_report(self.env.ref("base.user_admin"), company_id=self.env.company.id)
        self.assertFalse(
            self.env["scheduled.report"]
            .with_user(self.env.ref("base.user_admin"))
            .with_context(allowed_company_ids=company.ids)
            .search([("id", "=", report.id)])
        )
        report.sudo().company_id = company
        with self.assertRaises(AccessError):
            self._table(report, self.agent)

    def test_users_of_another_company(self):
        """The users of a report must have access to its company; without a company, everybody is accepted."""
        company = self.env["res.company"].create({"name": "Second company"})
        stranger = new_test_user(
            self.env, "sr_stranger", groups="base.group_user", company_id=company.id, company_ids=[company.id]
        )
        report = self._create_report(self.env.ref("base.user_admin"), company_id=self.env.company.id)
        with self.assertRaises(UserError):
            report.recipient_user_ids = stranger
        with self.assertRaises(UserError):
            report.run_user_id = stranger
        partner = self.env["res.partner"].create({"name": "Contact", "company_id": company.id})
        report.write({"company_id": False, "recipient_user_ids": stranger.ids, "recipient_partner_ids": partner.ids})
        with self.assertRaises(UserError):
            report.company_id = self.env.company

    def test_main_company_of_the_recipient(self):
        """Without a company on the report, the main company of the user comes first."""
        company = self.env["res.company"].create({"name": "Second company"})
        self.agent.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        self.report.company_id = False
        env = self.report.sudo()._with_rights_of(self.agent).env
        self.assertEqual(env.company, company)
        self.assertEqual(env.companies, self.agent.company_ids)

    def test_preview_uses_own_rights(self):
        self._restrict_partners(self.author)
        wizard_id = self.report.action_preview()["res_id"]
        body = self.env["scheduled.report.preview"].with_user(self.author).browse(wizard_id).body
        self.assertIn("Beta", body)
        self.assertNotIn("Gamma", body)
