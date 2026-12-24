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

# Above this many selected bills, the Print menu offers Original Bills without looking
# for a fallback document on each of them, to keep opening the menu fast.
MENU_CHECK_LIMIT = 20


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _render_qweb_pdf_prepare_streams(self, report_ref, data, res_ids=None):
        # Since Odoo 19 the account module renders this report on its own and reads only
        # message_main_attachment_id, without calling retrieve_attachment(); the fallback
        # to the logistic documents has to live here, in the same flow.
        if self._get_report(report_ref).report_name != ORIGINAL_VENDOR_BILL:
            return super()._render_qweb_pdf_prepare_streams(report_ref, data, res_ids=res_ids)

        invoices = self.env["account.move"].browse(res_ids)
        collected_streams = OrderedDict()
        for invoice in invoices:
            attachment = invoice.message_main_attachment_id
            if not self._is_printable_attachment(attachment):
                attachment = self._get_fallback_original_document(invoice)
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

    def get_valid_action_reports(self, model, record_ids):
        # The native action is shown only on bills with a main attachment (its domain);
        # show it also when the fallback finds a printable document, or the user cannot reach it.
        valid_ids = super().get_valid_action_reports(model, record_ids)
        if model != "account.move":
            return valid_ids
        hidden = self.filtered(lambda r: r.report_name == ORIGINAL_VENDOR_BILL and r.id not in valid_ids)
        if hidden:
            bills = (
                self.env["account.move"]
                .browse(record_ids)
                .filtered(lambda m: m.move_type in ("in_invoice", "in_refund", "in_receipt"))
            )
            # Checking a bill costs a few searches, so on a large selection the action is shown
            # without checking each one: printing still tells the user when nothing is found.
            if len(bills) > MENU_CHECK_LIMIT or any(self._get_fallback_original_document(bill) for bill in bills):
                valid_ids += hidden.ids
        return valid_ids

    @staticmethod
    def _is_printable_attachment(attachment):
        mimetype = attachment.mimetype or ""
        return bool(attachment) and (mimetype.startswith("application/pdf") or mimetype.startswith("image/"))

    def _get_fallback_original_document(self, invoice):
        """Original document for a bill without a printable main attachment.

        Only PDF files and images are taken, the formats the report can print. Files
        sent by the company's own users (e.g. the purchase order mailed to the vendor)
        are not documents of the vendor and are skipped. The bill's own attachments
        come first, then those of its purchase orders, then those of the receipts;
        within the same source, the newest one wins.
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
        if candidates:
            sent = (
                self.env["mail.message"]
                .sudo()
                .with_context(active_test=False)
                .search(
                    [
                        ("attachment_ids", "in", candidates.ids),
                        ("message_type", "=", "comment"),
                        ("subtype_id", "=", self.env.ref("mail.mt_comment").id),
                        ("author_id.user_ids.share", "=", False),
                    ]
                )
            )
            candidates -= sent.attachment_ids
        for model in FALLBACK_SOURCE_MODELS:
            found = candidates.filtered(lambda a, m=model: a.res_model == m)
            if model == "account.move":
                found = found.filtered(lambda a: a.res_id == invoice.id)
            if found:
                return found[:1]
        return Attachment
