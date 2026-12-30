# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models
from odoo.exceptions import UserError


class ReportWarrantyCertificate(models.AbstractModel):
    _name = "report.deltatech_warranty.report_warranty_certificate"
    _description = "Warranty Certificate"

    @api.model
    def _get_warranty_lines(self, invoice):
        return invoice.invoice_line_ids.filtered(
            lambda line: line.display_type == "product" and line.product_id.warranty_months > 0 and line.quantity > 0
        )

    @api.model
    def _get_report_values(self, docids, data=None):
        invoices = self.env["account.move"].browse(docids)
        lines = {
            invoice.id: self._get_warranty_lines(invoice)
            for invoice in invoices
            if invoice.state == "posted" and invoice.move_type in ("out_invoice", "out_receipt")
        }
        docs = invoices.filtered(lambda invoice: lines.get(invoice.id))
        if not docs:
            raise UserError(
                self.env._(
                    "A warranty certificate is issued only for posted customer invoices "
                    "with at least one product that has a warranty period."
                )
            )
        return {
            "doc_ids": docs.ids,
            "doc_model": "account.move",
            "docs": docs,
            "warranty_lines": lines,
        }
