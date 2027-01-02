# © 2027 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def _get_backend_theme_company(self):
        """Main active company: the first one in the cookie of the web client."""
        user = self.env.user
        first_id = (request.httprequest.cookies.get("cids") or "").split("-")[0]
        if first_id.isdigit() and int(first_id) in user._get_company_ids():
            return self.env["res.company"].browse(int(first_id))
        return user.company_id

    def webclient_rendering_context(self):
        context = super().webclient_rendering_context()
        bundle = self._get_backend_theme_company().sudo()._get_backend_theme_bundle(context["color_scheme"])
        if bundle:
            context["backend_theme_urls"] = self.env["ir.qweb"]._get_asset_link_urls(
                bundle, debug=request.session.debug
            )
        return context
