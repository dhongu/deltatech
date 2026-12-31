# © 2008-2026 Terrabit / Deltatech
# See README.rst file on addons root folder for license details

import base64
import io
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import pdf

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

REPORT = "account.report_original_vendor_bill"


def _blank_pdf():
    writer = pdf.PdfFileWriter()
    writer.add_blank_page(200, 200)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


@tagged("post_install", "-at_install")
class TestOriginalVendorBillFallback(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Attachment = cls.env["ir.attachment"]
        cls.Report = cls.env["ir.actions.report"]
        cls.pdf_raw = _blank_pdf()

        cls.purchase = cls.env["purchase.order"].create(
            {
                "partner_id": cls.partner_a.id,
                "order_line": [
                    (0, 0, {"product_id": cls.product_a.id, "product_qty": 1.0, "price_unit": 100.0}),
                ],
            }
        )
        cls.bill = cls._create_linked_bill()

    @classmethod
    def _create_linked_bill(cls):
        return cls.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": cls.partner_a.id,
                "invoice_date": "2026-01-01",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.product_a.id,
                            "quantity": 1.0,
                            "price_unit": 100.0,
                            "purchase_line_id": cls.purchase.order_line.id,
                        },
                    )
                ],
            }
        )

    def _attach(self, record, name, mimetype="application/pdf", raw=None):
        return self.Attachment.create(
            {
                "name": name,
                "type": "binary",
                "raw": raw or self.pdf_raw,
                "mimetype": mimetype,
                "res_model": record._name,
                "res_id": record.id,
            }
        )

    def _streams(self, bills):
        return self.Report._render_qweb_pdf_prepare_streams(REPORT, {}, res_ids=bills.ids)

    def test_fallback_to_purchase_order_document(self):
        """A bill without a main attachment prints the PDF of its purchase order."""
        po_doc = self._attach(self.purchase, "supplier_invoice.pdf")
        self.assertFalse(self.bill.message_main_attachment_id)

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], po_doc)

    def test_bill_own_document_comes_first(self):
        """The bill's own PDF wins over the documents of the purchase order and receipts."""
        self._attach(self.purchase, "po_document.pdf")
        bill_doc = self._attach(self.bill, "scan.pdf")

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], bill_doc)

    def test_fallback_to_receipt_document(self):
        """With nothing on the bill or the order, the receipt's PDF is printed (last source)."""
        self.purchase.button_confirm()
        receipt = self.purchase.picking_ids
        self.assertTrue(receipt)
        receipt_doc = self._attach(receipt, "delivery_note.pdf")

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], receipt_doc)

    def test_order_document_comes_before_receipt(self):
        """The purchase order's document wins over the receipt's one."""
        self.purchase.button_confirm()
        self._attach(self.purchase.picking_ids, "delivery_note.pdf")
        po_doc = self._attach(self.purchase, "po_document.pdf")

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], po_doc)

    def test_image_document_is_printed(self):
        """An image on the purchase order is taken and converted to PDF."""
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        image_doc = self._attach(self.purchase, "invoice_photo.png", mimetype="image/png", raw=png)

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], image_doc)
        self.assertTrue(streams[self.bill.id]["stream"].getvalue().startswith(b"%PDF"))

    def test_print_menu_shows_action_with_fallback(self):
        """Print → Original Bills is offered on a bill without main attachment only when a document is found."""
        action = self.env.ref("account.action_account_original_vendor_bill")

        self.assertNotIn(action.id, action.get_valid_action_reports("account.move", self.bill.ids))

        self._attach(self.purchase, "supplier_invoice.pdf")
        self.assertIn(action.id, action.get_valid_action_reports("account.move", self.bill.ids))

    def test_print_menu_large_selection_is_not_checked(self):
        """Above the limit, the action is offered without looking for a document on each bill."""
        action = self.env.ref("account.action_account_original_vendor_bill")
        Report = type(self.env["ir.actions.report"])
        with (
            patch("odoo.addons.deltatech_logistic_docs.models.ir_actions_report.MENU_CHECK_LIMIT", 0),
            patch.object(Report, "_get_fallback_original_document") as fallback,
        ):
            valid_ids = action.get_valid_action_reports("account.move", self.bill.ids)

        self.assertIn(action.id, valid_ids)
        fallback.assert_not_called()

    def test_order_mailed_to_vendor_is_skipped(self):
        """The purchase order PDF the company e-mailed to the vendor is not its original bill."""
        vendor_doc = self._attach(self.purchase, "vendor_invoice.pdf")
        sent_order = self._attach(self.purchase, "Purchase Order - P00001.pdf")
        self.purchase.message_post(
            body="Purchase order",
            attachment_ids=sent_order.ids,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
        )

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], vendor_doc)

    def test_vendor_note_attachment_is_kept(self):
        """A PDF logged as an internal note (e.g. the vendor's file forwarded by a colleague) is still taken."""
        vendor_doc = self._attach(self.purchase, "vendor_invoice.pdf")
        self.purchase.message_post(body="Vendor invoice", attachment_ids=vendor_doc.ids, subtype_xmlid="mail.mt_note")

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], vendor_doc)

    def test_unprintable_main_attachment_uses_fallback(self):
        """A main attachment that cannot be printed (e.g. a spreadsheet) does not block the fallback."""
        sheet = self._attach(
            self.bill,
            "details.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            raw=b"x",
        )
        self.bill.message_main_attachment_id = sheet
        po_doc = self._attach(self.purchase, "supplier_invoice.pdf")

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], po_doc)

    def test_main_attachment_is_kept(self):
        """The main attachment set by the user is still the one printed."""
        main_doc = self._attach(self.bill, "main.pdf")
        self._attach(self.bill, "newer.pdf")
        self.bill.message_main_attachment_id = main_doc

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], main_doc)

    def test_unprintable_formats_are_ignored(self):
        """XML (e-Factura) and text files are never taken as the original document."""
        self._attach(self.bill, "efactura.xml", mimetype="application/xml", raw=b"<x/>")
        self._attach(self.purchase, "note.txt", mimetype="text/plain", raw=b"1")

        with self.assertRaises(UserError):
            self._streams(self.bill)

    def test_mixed_batch(self):
        """In a batch, a bill with a main attachment no longer hides one that needs the fallback."""
        other_bill = self._create_linked_bill()
        main_doc = self._attach(other_bill, "main.pdf")
        other_bill.message_main_attachment_id = main_doc
        po_doc = self._attach(self.purchase, "po_document.pdf")

        streams = self._streams(self.bill | other_bill)

        self.assertEqual(streams[other_bill.id]["attachment"], main_doc)
        self.assertEqual(streams[self.bill.id]["attachment"], po_doc)

    def test_full_report_renders(self):
        """The whole report renders a PDF through the fallback."""
        self._attach(self.purchase, "supplier_invoice.pdf")

        content, report_type = self.Report.with_context(force_report_rendering=True)._render_qweb_pdf(
            REPORT, res_ids=self.bill.ids
        )

        self.assertEqual(report_type, "pdf")
        self.assertTrue(content.startswith(b"%PDF"))

    def test_receipt_domain_includes_purchase_bill_documents(self):
        """A receipt of a purchase order sees the main attachment of the order's bills."""
        bill_doc = self._attach(self.bill, "scan.pdf")
        self.bill.message_main_attachment_id = bill_doc
        self.purchase.button_confirm()
        receipt = self.purchase.picking_ids
        self.assertEqual(receipt.purchase_id, self.purchase)

        found = self.Attachment.search(receipt.get_attachment_domain())

        self.assertIn(bill_doc, found)

    def test_receipt_domain_includes_documents_of_every_bill(self):
        """A receipt sees the files attached to all the bills of its purchase order, main attachment or not."""
        other_bill = self._create_linked_bill()
        docs = self._attach(self.bill, "bill.xml", mimetype="application/xml", raw=b"<x/>")
        docs |= self._attach(other_bill, "other_bill.xml", mimetype="application/xml", raw=b"<x/>")
        self.assertFalse((self.bill | other_bill).message_main_attachment_id)
        self.purchase.button_confirm()

        found = self.Attachment.search(self.purchase.picking_ids.get_attachment_domain())

        self.assertEqual(found & docs, docs)
