# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _get_rendering_context(self, report, docids, data):
        """The labels of a store are printed in its language and with the taxes of its company"""
        data = super()._get_rendering_context(report, docids, data)
        docs = data.get("docs")
        if report.model == "product.product.label" and docs and len(docs.label_shop_id) == 1:
            shop = docs.label_shop_id
            data["docs"] = docs.with_company(shop.company_id).with_context(lang=shop.lang)
        return data

    def _render_template(self, template, values=None):
        docs = (values or {}).get("docs")
        if getattr(docs, "_name", None) == "product.product.label" and len(docs.label_shop_id) == 1:
            self = self.with_context(lang=docs.label_shop_id.lang)
        return super()._render_template(template, values)
