# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.base.models.ir_cron import IrCron

from .common import ScheduledReportCase


@tagged("post_install", "-at_install")
class TestDelivery(ScheduledReportCase):
    def _send(self, report=None):
        report = report or self.report
        last = self.env["mail.mail"].search([], order="id desc", limit=1).id or 0
        report.action_send_now()
        return self.env["mail.mail"].search([("id", ">", last)], order="id")

    def _logs(self):
        return self.env["scheduled.report.log"].search([("report_id", "=", self.report.id)], order="id")

    def _run_cron(self):
        with patch.object(IrCron, "_commit_progress", lambda *args, **kwargs: float("inf")):
            self.env["scheduled.report"]._cron_send_reports()

    def test_users_with_their_rights(self):
        self._restrict_partners(self.agent)
        self.report.recipient_user_ids = self.author | self.agent
        mails = self._send()
        self.assertEqual(len(mails), 2)
        by_address = {mail.email_to: mail.body_html for mail in mails}
        self.assertIn("Beta", by_address[self.author.email_formatted])
        self.assertNotIn("Beta", by_address[self.agent.email_formatted])
        self.assertIn("Gamma", by_address[self.agent.email_formatted])
        logs = self._logs()
        self.assertEqual({log.access_user_id: log.record_count for log in logs}, {self.author: 3, self.agent: 1})
        self.assertEqual(set(logs.mapped("state")), {"sent"})
        self.assertEqual(set(logs.mapped("source")), {"manual"})
        # autorul nu află câte înregistrări pot citi ceilalți
        self.assertEqual(self.report.with_user(self.author).log_ids.access_user_id, self.author)

    def test_responsible(self):
        self.report.write({"send_to_responsible": True, "responsible_field": "user_id"})
        mails = self._send()
        by_address = {mail.email_to: mail.body_html for mail in mails}
        self.assertEqual(set(by_address), {self.author.email_formatted, self.agent.email_formatted})
        self.assertIn("Beta", by_address[self.author.email_formatted])
        self.assertNotIn("Gamma", by_address[self.author.email_formatted])

    def test_external(self):
        """Contacts receive what the "Run As" user can read, without links."""
        self._restrict_partners(self.author)
        partner = self.env["res.partner"].create({"name": "Client", "email": "client@example.com"})
        self.report.write({"recipient_partner_ids": partner.ids, "recipient_emails": "a@example.com, b@example.com"})
        mails = self._send()
        self.assertEqual(len(mails), 3)
        for mail in mails:
            self.assertIn("Beta", mail.body_html)
            self.assertNotIn("Gamma", mail.body_html)
            self.assertNotIn("/odoo/", mail.body_html)
        self.assertEqual(self._logs().access_user_id, self.author)

    def test_language_of_the_recipient(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        self.agent.lang = "fr_FR"
        self.report.with_context(lang="en_US").name = "Customers"
        self.report.with_context(lang="fr_FR").name = "Clients"
        self.report.recipient_user_ids = self.author | self.agent
        self.assertEqual(set(self._send().mapped("subject")), {"Customers", "Clients"})

    def test_attachments(self):
        self.report.write({"format_xlsx": True, "format_table": False, "recipient_user_ids": self.author.ids})
        mail = self._send()
        self.assertTrue(mail.attachment_ids.name.endswith(".xlsx"))
        self.assertNotIn("Beta", mail.body_html)
        attachment = mail.attachment_ids
        self.assertTrue(attachment.raw.content.startswith(b"PK"), "The file is attached as it was generated")
        mail.unlink()
        self.assertFalse(attachment.exists(), "The file is deleted with the e-mail")

    def test_export_right(self):
        """Without the export right the user receives the table instead of the file."""
        self.report.write({"format_xlsx": True, "format_table": False, "recipient_user_ids": self.agent.ids})
        mail = self._send()
        self.assertFalse(mail.attachment_ids)
        self.assertIn("Beta", mail.body_html)
        self.assertTrue(self._logs().message)

    def test_empty(self):
        self.report.write({"domain": "[('ref', '=', 'nothing')]", "recipient_user_ids": self.author.ids})
        self.assertFalse(self._send())
        self.assertEqual(self._logs().state, "empty")
        self.report.skip_empty = False
        self.assertEqual(len(self._send()), 1)

    def test_blocked_recipient_does_not_stop_the_others(self):
        self.env["ir.access"].search([("model_id.model", "=", "res.partner.category")]).unlink()
        self.report.recipient_user_ids = self.author | self.agent
        self.agent.email = False
        self.assertEqual(len(self._send()), 1)
        self.assertEqual(sorted(self._logs().mapped("state")), ["failed", "sent"])
        self.assertIn("1", self.report.message_ids[0].body)

    def test_no_recipient(self):
        with self.assertRaises(UserError):
            self.report.action_send_now()

    def test_cron(self):
        self.report.recipient_user_ids = self.author
        self.report.sudo().next_run = fields.Datetime.now() - timedelta(days=3)
        archived = self._create_report(self.author, active=False, recipient_user_ids=self.author.ids)
        self._run_cron()
        self.assertEqual(self._logs().source, "schedule", "A missed sending is done once")
        self.assertGreater(self.report.next_run, fields.Datetime.now())
        self.assertFalse(archived.sudo().log_ids)
        self._run_cron()
        self.assertEqual(len(self._logs()), 1)

    @mute_logger("odoo.addons.deltatech_scheduled_report.models.scheduled_report_delivery")
    def test_cron_error(self):
        """A report with an error is reported and does not block the next one."""
        second = self._create_report(self.author, recipient_user_ids=self.author.ids)
        reports = (self.report | second).sudo()
        self.report.recipient_user_ids = self.author
        reports.next_run = fields.Datetime.now() - timedelta(hours=1)
        original = type(self.report)._get_table

        def _get_table(report, *args):
            if report.id == self.report.id:
                raise ValueError("broken")
            return original(report, *args)

        with patch.object(type(self.report), "_get_table", _get_table):
            self._run_cron()
        self.assertEqual(self._logs().state, "failed")
        self.assertEqual(second.sudo().log_ids.state, "sent")

    def test_old_logs_are_deleted(self):
        self.report.recipient_user_ids = self.author
        self._send()
        self._logs().date = fields.Datetime.now() - timedelta(days=400)
        self.env["scheduled.report.log"]._gc_logs()
        self.assertFalse(self._logs())

    def test_inactive_user(self):
        self.report.recipient_user_ids = self.author | self.agent
        self.agent.active = False
        self.assertEqual(self._send().email_to, self.author.email_formatted)
