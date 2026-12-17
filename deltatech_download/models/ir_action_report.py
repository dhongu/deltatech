# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    direct_download = fields.Boolean()

    def _get_readable_fields(self):
        # without this, clean_action drops the flag when the action is loaded
        # from the Print menu (/web/action/load)
        return super()._get_readable_fields() | {"direct_download"}

    def report_action(self, docids, data=None, config=True):
        action = super().report_action(docids, data=data, config=config)
        if action.get("type") == "ir.actions.report":
            action["direct_download"] = self.direct_download
        else:
            # layout configurator: the report action is carried in the context
            context = action.get("context")
            if isinstance(context, dict) and isinstance(context.get("report_action"), dict):
                context["report_action"]["direct_download"] = self.direct_download
        return action
