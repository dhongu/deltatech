# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import email_normalize, parse_contact_from_email

# Models which can be created from an email, when they are installed.
CREATE_MODELS = ["crm.lead", "helpdesk.ticket", "project.task", "res.partner"]


class MailUnassignedAssign(models.TransientModel):
    _name = "mail.unassigned.assign"
    _description = "Assign Emails"

    unassigned_ids = fields.Many2many("mail.unassigned", string="Emails", required=True)
    mode = fields.Selection(
        [("existing", "Existing record"), ("new", "New record")], "Assign to", default="existing", required=True
    )
    target_ref = fields.Reference(
        selection=lambda self: self.env["ir.model"]._mail_routing_target_models(),
        string="Record",
        compute="_compute_target_ref",
        store=True,
        readonly=False,
    )
    new_model = fields.Selection(selection="_selection_new_model", string="Create")

    @api.model
    def _selection_new_model(self):
        IrModel = self.env["ir.model"].sudo()
        return [
            (model, IrModel._get(model).name)
            for model in CREATE_MODELS
            if model in self.env and self.env[model].has_access("create")
        ]

    @api.depends("unassigned_ids")
    def _compute_target_ref(self):
        """Propose the contact of the sender, if there is only one."""
        for wizard in self:
            emails = {email_normalize(mail.email_from) for mail in wizard.unassigned_ids}
            partner = self.env["res.partner"]
            if len(emails) == 1 and all(emails):
                partner = self.env["mail.thread"]._partner_find_from_emails_single(list(emails), no_create=True)
            can_write = partner and partner.has_access("write")
            wizard.target_ref = f"res.partner,{partner.id}" if can_write else False

    def _get_custom_values(self, mail):
        """Values of the new record which the model does not take from the email."""
        if self.new_model == "res.partner":
            name, email = parse_contact_from_email(mail.email_from)
            return {"name": name or email or mail.email_from}
        if self.new_model == "project.task":
            # without a project the task is private, visible only to its assignees
            return {"user_ids": [Command.link(self.env.uid)]}
        return {}

    def action_assign(self):
        self.ensure_one()
        if self.mode == "existing":
            if not self.target_ref:
                raise UserError(self.env._("Choose the record to which the emails are assigned."))
            for mail in self.unassigned_ids.sorted("date"):
                mail._assign(self.target_ref._name, record=self.target_ref)
            return self.target_ref.get_record_default_action()

        if not self.new_model:
            raise UserError(self.env._("Choose what to create from the emails."))
        records = self.env[self.new_model]
        for mail in self.unassigned_ids.sorted("date"):
            record = mail._assign(self.new_model, custom_values=self._get_custom_values(mail))
            if self.new_model == "res.partner":
                self._complete_new_partner(record, mail)
            records += record
        if len(records) == 1:
            return records.get_record_default_action()
        return {
            "type": "ir.actions.act_window",
            "name": self.env["ir.model"].sudo()._get(self.new_model).name,
            "res_model": self.new_model,
            "view_mode": "list,form",
            "domain": [("id", "in", records.ids)],
        }

    def _complete_new_partner(self, partner, mail):
        """The contact did not exist when the author of the message was searched."""
        partner.email = email_normalize(mail.email_from) or mail.email_from
        partner.sudo().message_ids.filtered(lambda m: m.message_type == "email" and not m.author_id).author_id = partner
