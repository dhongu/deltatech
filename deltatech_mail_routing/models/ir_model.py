# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models

# Mail threads which are not business documents.
EXCLUDED_MODELS = {"discuss.channel", "mail.thread", "mail.blacklist"}


class IrModel(models.Model):
    _inherit = "ir.model"

    @api.model
    def _mail_routing_target_models(self):
        """Models with a chatter on which the current user can write, as a selection."""
        result = []
        for ir_model in self.sudo().search([("is_mail_thread", "=", True), ("transient", "=", False)]):
            Model = self.env.get(ir_model.model)
            if (
                Model is not None
                and not Model._abstract
                and ir_model.model not in EXCLUDED_MODELS
                and Model.has_access("write")
            ):
                result.append((ir_model.model, ir_model.name))
        return sorted(result, key=lambda item: item[1])
