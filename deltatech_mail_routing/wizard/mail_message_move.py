# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from collections import defaultdict

from odoo import fields, models
from odoo.exceptions import UserError

MOVABLE_TYPES = ("email", "comment", "email_outgoing", "out_of_office")


class MailMessageMove(models.TransientModel):
    _name = "mail.message.move"
    _description = "Move Messages"

    message_ids = fields.Many2many("mail.message", string="Messages", required=True)
    target_ref = fields.Reference(
        selection=lambda self: self.env["ir.model"]._mail_routing_target_models(), string="Move to", required=True
    )

    def action_move(self):
        self.ensure_one()
        target = self.target_ref
        target.check_access("write")
        messages = self.message_ids
        messages.check_access("read")

        by_origin = defaultdict(self.env["mail.message"].sudo().browse)
        for message in messages.sudo():
            if (
                message.message_type not in MOVABLE_TYPES
                or message.tracking_value_ids
                or message.model not in self.env
                or message.model == "discuss.channel"
                or not message.res_id
            ):
                raise UserError(
                    self.env._(
                        "Only emails, comments and notes written on a record can be moved, not notifications, "
                        "field changes or Discuss messages."
                    )
                )
            origin = self.env[message.model].browse(message.res_id)
            if origin == target:
                raise UserError(self.env._("The message is already on %s.", target.display_name))
            by_origin[origin] += message
        for origin in by_origin:
            origin.check_access("write")
        for origin, origin_messages in by_origin.items():
            self._move(origin, origin_messages, target)
        return {"type": "ir.actions.act_window_close", "infos": {"moved": True}}

    def _move(self, origin, messages, target):
        """Move the messages of one record. The access was checked, ``messages`` is in sudo."""
        self._move_attachments(origin, messages, target)
        company = target._mail_get_companies(default=self.env.company)[target.id]
        for message in messages:
            values = {
                "model": target._name,
                "res_id": target.id,
                "record_company_id": company.id,
                "record_alias_domain_id": target._mail_get_alias_domains(default_company=company)[target.id].id,
            }
            if message.parent_id not in messages:
                values["parent_id"] = False
            subtype = message.subtype_id
            if subtype.res_model and subtype.res_model != target._name:
                values["subtype_id"] = self.env.ref("mail.mt_note" if subtype.internal else "mail.mt_comment").id
            message.write(values)
        for message in messages:
            origin._message_log(
                body=self.env._(
                    'The message "%(subject)s" of %(author)s was moved to %(record)s.',
                    subject=message.subject or message.preview or "",
                    author=message.author_id.name or message.email_from or "",
                    record=target._get_html_link(),
                )
            )

    def _move_attachments(self, origin, messages, target):
        for message in messages:
            for attachment in message.attachment_ids:
                if (attachment.res_model, attachment.res_id) != (origin._name, origin.id):
                    continue
                is_shared = message.search_count(
                    [("attachment_ids", "in", attachment.ids), ("id", "not in", messages.ids)], limit=1
                )
                if is_shared:
                    # another message of the origin still needs it
                    copy = attachment.copy({"res_model": target._name, "res_id": target.id})
                    message.attachment_ids = message.attachment_ids - attachment + copy
                    continue
                if "message_main_attachment_id" in origin and origin.sudo().message_main_attachment_id == attachment:
                    origin.sudo().message_main_attachment_id = False
                attachment.write({"res_model": target._name, "res_id": target.id})
