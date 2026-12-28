# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import logging

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.fields import Domain
from odoo.tools.binary import BinaryBytes
from odoo.tools.mail import email_split_and_format_normalize

_logger = logging.getLogger(__name__)

XLSX_MIMETYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ScheduledReport(models.Model):
    _inherit = "scheduled.report"  # pylint: disable=consider-merging-classes-inherited

    @api.model
    def _cron_send_reports(self):
        """Sends the due reports. A sending missed while the server was stopped is done once."""
        now = fields.Datetime.now()
        reports = self.search([("next_run", "<=", now)], order="next_run, id")
        self.env["ir.cron"]._commit_progress(remaining=len(reports))
        for report in reports:
            # e-mailurile și următoarea dată se salvează împreună: o reluare nu trimite de două ori
            report = report.try_lock_for_update().filtered(lambda r: r.next_run and r.next_run <= now)
            if report:
                try:
                    with self.env.cr.savepoint():
                        report._deliver("schedule")
                except Exception:
                    _logger.exception("Scheduled report %s failed", report.id)
                report.next_run = report._get_next_run(now)
            if not self.env["ir.cron"]._commit_progress(1):
                break

    def _with_rights_of(self, user, lang=None, tz=None):
        """The report in the environment of a user, whose access rights are used to read the data."""
        self.ensure_one()
        companies = self.company_id or user.company_ids
        if not user.active or user.share or user._is_superuser() or not companies <= user.company_ids:
            raise AccessError(self.env._("The user cannot read the data of this report."))
        # contextul se reface de la zero: cel al cronului sau al autorului nu trebuie să ajungă la destinatar
        context = {
            "lang": lang or user.lang or "en_US",
            "tz": tz or user.tz or self.tz,
            "allowed_company_ids": (user.company_id & companies | companies).ids,
        }
        return self.with_env(self.env(user=user.id, su=False, context=context))

    def _get_targets(self):
        """What to send: the user whose rights are used, the address and the additional filter."""
        self.ensure_one()
        targets = [
            {"user": user, "email": user.email_formatted, "name": user.name, "links": True}
            for user in self.recipient_user_ids
            if user.active
        ]
        if self.send_to_responsible:
            field = self.responsible_field
            # responsabilii se caută cu drepturile „Rulează ca”; fiecare își citește apoi rândurile cu ale lui
            report = self._with_rights_of(self.run_user_id)
            domain = report._get_search_domain() & Domain(field, "!=", False)
            responsibles = self.env["res.users"]
            for (user,) in report.env[self.model]._read_group(domain, [field]):
                responsibles |= self.env["res.users"].browse(user.id)
            for user in responsibles - self.recipient_user_ids:
                if user.active and not user.share:
                    targets.append(
                        {
                            "user": user,
                            "email": user.email_formatted,
                            "name": user.name,
                            "links": True,
                            "domain": Domain(field, "=", user.id),
                        }
                    )
        external = {"user": self.run_user_id, "links": False, "tz": self.tz}
        for partner in self.recipient_partner_ids:
            targets.append(
                {**external, "email": partner.email_formatted, "name": partner.display_name, "lang": partner.lang}
            )
        for email in email_split_and_format_normalize(self.recipient_emails or ""):
            targets.append({**external, "email": email, "name": email, "lang": self.run_user_id.lang})
        return targets

    def _deliver(self, source):
        """One e-mail and one log line per recipient; the error of a recipient does not stop the others."""
        self.ensure_one()
        try:
            targets = self._get_targets()
        except (AccessError, UserError) as error:
            self._log(source, self.run_user_id, self.run_user_id.name, "blocked", message=str(error))
            self._notify_owner(1)
            return
        failed = 0
        for target in targets:
            count, message = 0, False
            try:
                with self.env.cr.savepoint():
                    count, state, message = self._deliver_to(target)
            except AccessError as error:
                state, message = "blocked", str(error)
            except UserError as error:
                state, message = "failed", str(error)
            except Exception:
                _logger.exception("Scheduled report %s failed for %s", self.id, target["user"].id)
                state, message = "failed", self.env._("Unexpected error, see the server log.")
            failed += state in ("blocked", "failed")
            self._log(source, target["user"], target["name"], state, count, message)
        if failed:
            self._notify_owner(failed)

    def _deliver_to(self, target):
        user = target["user"]
        if not target["email"]:
            raise UserError(self.env._("The recipient has no e-mail address."))
        report = self._with_rights_of(user, target.get("lang"), target.get("tz"))
        table = report._get_table(target.get("domain"))
        if not table["count"] and self.skip_empty:
            return 0, "empty", False
        message = False
        attachments = []
        today = fields.Date.context_today(report)
        filename = f"{report.sudo().name} {today}".replace("/", "-")
        if self.format_xlsx:
            if user.has_group("base.group_allow_export"):
                attachments.append((f"{filename}.xlsx", report._render_xlsx(table), XLSX_MIMETYPE))
            else:
                message = self.env._("Without XLSX: the user is not allowed to export data.")
        if self.format_pdf:
            attachments.append((f"{filename}.pdf", report._render_pdf(table), "application/pdf"))
        definition = report.sudo()
        body = report.env["ir.qweb"]._render(
            "deltatech_scheduled_report.mail_body",
            {
                "title": definition.name,
                "note": definition.note,
                "company": self.company_id or user.company_id,
                "count": table["count"],
                "table": report._render_table(table, target["links"])
                if self.format_table or not attachments
                else False,
                "truncated": table["count"] > report._limit_table(table)["shown"],
                "shown": report._limit_table(table)["shown"],
                "attachments": bool(attachments),
            },
        )
        company = self.company_id or user.company_id
        mail = (
            self.env["mail.mail"]
            .sudo()
            .create(
                {
                    "subject": definition.name,
                    "body_html": body,
                    "email_from": company.partner_id.email_formatted or self.run_user_id.email_formatted,
                    "reply_to": self.user_id.email_formatted or company.partner_id.email_formatted,
                    "email_to": target["email"],
                    "author_id": self.user_id.partner_id.id,
                    "auto_delete": True,
                    # res_id 0 pe mail.message: fișierele se șterg odată cu e-mailul trimis
                    "attachment_ids": [
                        (
                            0,
                            0,
                            {
                                "name": name,
                                "raw": BinaryBytes(content),
                                "mimetype": mimetype,
                                "res_model": "mail.message",
                                "res_id": 0,
                            },
                        )
                        for name, content, mimetype in attachments
                    ],
                }
            )
        )
        self.env.ref("mail.ir_cron_mail_scheduler_action").sudo()._trigger()
        return table["count"], "sent" if mail else "failed", message

    def _log(self, source, user, recipient, state, count=0, message=False):
        self.env["scheduled.report.log"].sudo().create(
            {
                "report_id": self.id,
                "source": source,
                "recipient": recipient,
                "access_user_id": user.id,
                "record_count": count,
                "state": state,
                "message": message,
            }
        )

    def _notify_owner(self, count):
        report = self.with_context(lang=self.user_id.lang)
        report.message_post(
            body=report.env._(
                "The report could not be sent to %s recipient(s). The reason is in the sending log, visible to the "
                "managers.",
                count,
            ),
            partner_ids=self.user_id.partner_id.ids,
        )
