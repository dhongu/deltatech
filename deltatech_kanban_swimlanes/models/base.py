# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class Base(models.AbstractModel):
    _inherit = "base"

    def _open_groups(self, **kwargs):
        # Odoo opens only the top-level groups by itself: nested groups stay folded unless
        # their field has a fold flag (stages). In a swimlane kanban the nested groups are
        # the columns, so they are opened like the columns of a normal kanban.
        if self.env.context.get("kanban_swimlanes"):
            kwargs["auto_unfold"] = True
        return super()._open_groups(**kwargs)
