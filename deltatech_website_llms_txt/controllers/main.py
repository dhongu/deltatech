# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import http
from odoo.http import request


class WebsiteLlmsTxt(http.Controller):
    @http.route("/llms.txt", type="http", auth="public", website=True, multilang=False, sitemap=False)
    def llms_txt(self, **kwargs):
        website = request.website
        if not website.llms_txt_enabled:
            raise request.not_found()
        # the file has no language prefix in its url: it is written in the default language of the site
        website = website.sudo().with_context(lang=website.default_lang_id.code)
        content = website._get_llms_txt()
        return request.make_response(content, headers=[("Content-Type", "text/plain; charset=utf-8")])
