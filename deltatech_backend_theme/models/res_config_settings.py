# © 2027 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    backend_palette = fields.Selection(related="company_id.backend_palette", readonly=False, required=True)
    backend_palette_color = fields.Char(related="company_id.backend_palette_color", readonly=False)

    def action_backend_palette_main_color(self):
        return self._set_backend_palette_logo_color(0)

    def action_backend_palette_second_color(self):
        return self._set_backend_palette_logo_color(1)

    def _set_backend_palette_logo_color(self, index):
        self.ensure_one()
        color = self.company_id._get_backend_logo_colors()[index]
        if not color:
            raise UserError(self.env._("No color can be read from the logo. Upload a PNG or JPG logo."))
        self.company_id.write({"backend_palette": "logo", "backend_palette_color": color})
        return {"type": "ir.actions.client", "tag": "reload"}
