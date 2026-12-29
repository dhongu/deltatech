# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models


class CatchallMail(Exception):
    """The email was written to the catchall address and would be bounced."""


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    @api.model
    def _detect_write_to_catchall(self, msg_dict):
        result = super()._detect_write_to_catchall(msg_dict)
        if result and self.env.context.get("mail_routing_keep_catchall"):
            # The standard code bounces the email right after this check.
            raise CatchallMail()
        return result

    @api.model
    def _detect_loop_sender(self, message, message_dict, routes):
        # An email assigned by hand is not part of a loop, no matter how many the sender wrote.
        if self.env.context.get("mail_routing_target"):
            return False
        return super()._detect_loop_sender(message, message_dict, routes)

    @api.model
    def message_route(self, message, message_dict, model=None, thread_id=None, custom_values=None):
        target = self.env.context.get("mail_routing_target")
        if target:
            return self._mail_routing_forced_route(message_dict, *target)

        get_param = self.env["ir.config_parameter"].sudo().get_param
        thread = self
        if get_param("deltatech_mail_routing.keep_catchall"):
            thread = self.with_context(mail_routing_keep_catchall=True)
        try:
            return super(MailThread, thread).message_route(
                message, message_dict, model=model, thread_id=thread_id, custom_values=custom_values
            )
        except CatchallMail:
            reason = "catchall"
        except ValueError as error:
            # Configuration errors of an alias are also ValueError and must stay visible.
            if not str(error).startswith("No possible route found") or not get_param(
                "deltatech_mail_routing.keep_unrouted"
            ):
                raise
            reason = "no_route"
        self.env["mail.unassigned"].sudo()._create_from_email(message, message_dict, reason)
        return []

    @api.model
    def _mail_routing_forced_route(self, message_dict, model, thread_id, custom_values):
        parent = self.env["mail.message"].sudo().browse(message_dict.get("parent_id") or [])
        if parent and (parent.model, parent.res_id) != (model, thread_id):
            message_dict.pop("parent_id")
        return [(model, thread_id, custom_values, self.env.uid, None)]
