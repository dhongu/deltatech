# © 2008-2026 Terrabit / Deltatech
# See README.rst file on addons root folder for license details

import base64
import io

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import pdf

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

REPORT = "account.report_original_vendor_bill"


def _blank_pdf():
    writer = pdf.PdfFileWriter()
    writer.addBlankPage(200, 200)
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
        cls.pdf_datas = base64.b64encode(_blank_pdf())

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

    def _attach(self, record, name, mimetype="application/pdf", datas=None):
        return self.Attachment.create(
            {
                "name": name,
                "type": "binary",
                "datas": datas or self.pdf_datas,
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

    def test_main_attachment_is_kept(self):
        """The main attachment set by the user is still the one printed."""
        main_doc = self._attach(self.bill, "main.pdf")
        self._attach(self.bill, "newer.pdf")
        self.bill.message_main_attachment_id = main_doc

        streams = self._streams(self.bill)

        self.assertEqual(streams[self.bill.id]["attachment"], main_doc)

    def test_unprintable_formats_are_ignored(self):
        """XML (e-Factura) and text files are never taken as the original document."""
        self._attach(self.bill, "efactura.xml", mimetype="application/xml", datas=base64.b64encode(b"<x/>"))
        self._attach(self.purchase, "note.txt", mimetype="text/plain", datas=base64.b64encode(b"1"))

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
