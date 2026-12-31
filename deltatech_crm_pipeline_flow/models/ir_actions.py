from odoo import fields, models


class IrActionsActWindowView(models.Model):
    _inherit = "ir.actions.act_window.view"

    view_mode = fields.Selection(
        selection_add=[("pipeline_flow", "Pipeline Flow")],
        ondelete={"pipeline_flow": "cascade"},
    )
