# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import email_normalize_all
from odoo.tools.binary import BinaryBytes


class MailUnassigned(models.Model):
    _name = "mail.unassigned"
    _description = "Unassigned Email"
    _order = "date desc, id desc"
    _rec_name = "subject"

    subject = fields.Char(readonly=True)
    email_from = fields.Char("From", readonly=True)
    partner_id = fields.Many2one("res.partner", "Contact", readonly=True, index="btree_not_null")
    email_to = fields.Char("To", readonly=True)
    email_cc = fields.Char("Cc", readonly=True)
    date = fields.Datetime(readonly=True, default=fields.Datetime.now)
    body = fields.Html(readonly=True, sanitize_style=True)
    attachment_ids = fields.Many2many("ir.attachment", string="Attachments", readonly=True, bypass_search_access=True)
    source = fields.Binary("Original Email", attachment=True, readonly=True)
    source_name = fields.Char(compute="_compute_source_name")
    strip_attachments = fields.Boolean(
        readonly=True, help="The incoming mail server is set to drop the attachments of the emails."
    )
    message_id = fields.Char("Message-Id", readonly=True, index=True)
    company_id = fields.Many2one("res.company", "Company", readonly=True, index=True)
    reason = fields.Selection(
        [("no_route", "No destination"), ("catchall", "Sent to the catchall address")], readonly=True, required=True
    )
    state = fields.Selection(
        [("new", "New"), ("assigned", "Assigned"), ("ignored", "Ignored")],
        "Status",
        default="new",
        readonly=True,
        required=True,
        index=True,
    )
    res_model = fields.Char("Assigned Model", readonly=True)
    res_id = fields.Many2oneReference("Assigned Record", model_field="res_model", readonly=True)

    def _compute_source_name(self):
        for mail in self:
            mail.source_name = f"email-{mail.id}.eml"

    @api.model
    def _create_from_email(self, message, message_dict, reason):
        """Store an email received by the gateway. An email already stored is not duplicated."""
        existing = self.search([("message_id", "=", message_dict["message_id"])], limit=1)
        if existing:
            return existing
        MailThread = self.env["mail.thread"]
        partner = MailThread._partner_find_from_emails_single([message_dict["email_from"]], no_create=True)
        mail = self.create(
            {
                "subject": message_dict.get("subject") or self.env._("No Subject"),
                "email_from": message_dict["email_from"],
                "partner_id": partner.id,
                "email_to": message_dict["to"],
                "email_cc": message_dict["cc"],
                "date": message_dict.get("date") or fields.Datetime.now(),
                "body": message_dict.get("body"),
                # keep the headers as they were received
                "source": BinaryBytes(message.as_bytes(policy=message.policy.clone(refold_source="none"))),
                "strip_attachments": "attachments" not in message_dict,
                "message_id": message_dict["message_id"],
                "company_id": self._find_company(message_dict).id,
                "reason": reason,
            }
        )
        if message_dict.get("attachments"):
            mail.write(
                MailThread._process_attachments_for_post(
                    message_dict["attachments"],
                    [],
                    {"model": self._name, "res_id": mail.id, "body": message_dict.get("body")},
                )
            )
        return mail

    @api.model
    def _find_company(self, message_dict):
        """Company of the alias domain to which the email was sent, empty when it is not certain."""
        recipients = f"{message_dict['recipients']},{message_dict['recipients_cc']}"
        domains = {email.partition("@")[2] for email in email_normalize_all(recipients)}
        companies = self.env["mail.alias.domain"].search([("name", "in", list(domains))]).company_ids
        return companies if len(companies) == 1 else companies.browse()

    def action_assign(self):
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Assign"),
            "res_model": "mail.unassigned.assign",
            "view_mode": "form",
            "target": "new",
            "context": {"default_unassigned_ids": self.ids},
        }

    def action_ignore(self):
        self._set_state("new", "ignored")

    def action_restore(self):
        self._set_state("ignored", "new")

    def _set_state(self, old, new):
        self.check_access("read")
        # The users only read the emails; the status changes through these actions.
        self.sudo().filtered(lambda mail: mail.state == old).state = new

    def action_open_record(self):
        self.ensure_one()
        if self.res_model not in self.env or not self.env[self.res_model].browse(self.res_id).exists():
            raise UserError(self.env._("The record to which the email was assigned no longer exists."))
        return self.env[self.res_model].browse(self.res_id).get_record_default_action()

    def _assign(self, model, record=None, custom_values=None):
        """Pass the email again through the gateway, as the current user, with a fixed destination.

        :return: the record on which the email was posted
        """
        self.ensure_one()
        self.check_access("read")
        mail = self.sudo()
        if mail.state == "assigned":
            raise UserError(self.env._('The email "%s" is already assigned.', mail.subject))
        if self.env["mail.message"].sudo().search_count([("message_id", "=", mail.message_id)], limit=1):
            raise UserError(self.env._('The email "%s" is already in Odoo, on another record.', mail.subject))
        if record:
            record.check_access("write")
        posted_on = (
            self.env["mail.thread"]
            .with_context(mail_routing_target=(model, record.id if record else False, custom_values))
            .message_process(model, mail.source.content, strip_attachments=mail.strip_attachments)
        )
        if not posted_on:
            raise UserError(self.env._('The email "%s" could not be assigned.', mail.subject))
        mail.write({"state": "assigned", "res_model": model, "res_id": posted_on.id})
        return self.env[model].browse(posted_on.id)
