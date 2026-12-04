# ©  2008-2022 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from collections import OrderedDict
from zlib import error as zlib_error

from odoo import models
from odoo.exceptions import UserError
from odoo.fields import Domain
from odoo.tools import pdf

ORIGINAL_VENDOR_BILL = "account.report_original_vendor_bill"

# Where the fallback looks for the original document, in order of preference.
# Sale orders are left out on purpose: they never hold a vendor's document.
FALLBACK_SOURCE_MODELS = ("account.move", "purchase.order", "stock.picking")


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _render_qweb_pdf_prepare_streams(self, report_ref, data, res_ids=None):
        # In Odoo 19 the account module renders this report on its own and reads only
        # message_main_attachment_id, without calling retrieve_attachment(); the fallback
        # to the logistic documents has to live here, in the same flow.
        if self._get_report(report_ref).report_name != ORIGINAL_VENDOR_BILL:
            return super()._render_qweb_pdf_prepare_streams(report_ref, data, res_ids=res_ids)

        invoices = self.env["account.move"].browse(res_ids)
        collected_streams = OrderedDict()
        for invoice in invoices:
            attachment = invoice.message_main_attachment_id or self._get_fallback_original_document(invoice)
            attachment = self._prepare_local_attachments(attachment.sudo())
            if not attachment:
                continue
            stream = pdf.to_pdf_stream(attachment)
            if not stream:
                continue
            if attachment.res_model:
                record = self.env[attachment.res_model].browse(attachment.res_id)
                try:
                    stream = pdf.add_banner(stream, record.display_name or "", logo=True)
                except (
                    ValueError,
                    pdf.PdfReadError,
                    TypeError,
                    zlib_error,
                    NotImplementedError,
                    pdf.DependencyError,
                    ArithmeticError,
                ):
                    record._message_log(
                        body=self.env._(
                            "There was an error when trying to add the banner to the original PDF.\n"
                            "Please make sure the source file is valid."
                        )
                    )
            collected_streams[invoice.id] = {
                "stream": stream,
                "attachment": attachment,
            }

        if not collected_streams:
            raise UserError(
                self.env._("No original purchase document could be found for any of the selected purchase documents.")
            )
        return collected_streams

    def _get_fallback_original_document(self, invoice):
        """Original document for a bill that has no main attachment.

        Only PDF files and images are taken, the formats the report can print. The
        bill's own attachments come first, then those of its purchase orders, then
        those of the receipts; within the same source, the newest one wins.
        """
        Attachment = self.env["ir.attachment"]
        if not invoice.is_invoice():
            return Attachment
        domain = Domain.AND(
            [
                Domain(invoice.get_attachment_domain()),
                Domain("res_model", "in", FALLBACK_SOURCE_MODELS),
                Domain("mimetype", "=", "application/pdf") | Domain("mimetype", "=like", "image/%"),
            ]
        )
        candidates = Attachment.search(domain, order="create_date desc, id desc")
        for model in FALLBACK_SOURCE_MODELS:
            found = candidates.filtered(lambda a, m=model: a.res_model == m)
            if model == "account.move":
                found = found.filtered(lambda a: a.res_id == invoice.id)
            if found:
                return found[:1]
        return Attachment
