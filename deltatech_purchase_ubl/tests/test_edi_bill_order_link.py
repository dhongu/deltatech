# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestEdiBillOrderLink(TransactionCase):
    """An electronic bill is linked to its order only when the order has something to invoice."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "EDI Link Vendor", "is_company": True})
        cls.product = cls.env["product.product"].create(
            {
                "name": "EDI Link Tire",
                "is_storable": True,
                "purchase_ok": True,
                "purchase_method": "receive",
                "supplier_taxes_id": [(6, 0, [])],
            }
        )
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "order_line": [
                    (0, 0, {"product_id": cls.product.id, "product_qty": 2, "price_unit": 100.0, "tax_ids": []})
                ],
            }
        )
        cls.order.button_confirm()

    def _edi_bill(self, ref):
        return self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.vendor.id,
                "invoice_origin": self.order.name,
                "ref": ref,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {"product_id": self.product.id, "quantity": 2, "price_unit": 100.0, "tax_ids": []},
                    )
                ],
            }
        )

    def test_not_received_keeps_document_lines(self):
        bill = self._edi_bill("INV-NOT-RECEIVED")
        bill._link_bill_origin_to_purchase_orders()
        lines = bill.invoice_line_ids.filtered(lambda line: line.display_type == "product")
        self.assertEqual(lines.mapped("quantity"), [2.0])
        self.assertFalse(lines.purchase_line_id)
        self.assertEqual(bill.amount_total, 200.0)
        self.assertEqual(bill.ref, "INV-NOT-RECEIVED")

    def test_received_links_order_and_keeps_ref(self):
        picking = self.order.picking_ids
        picking.move_ids.quantity = 2
        picking.button_validate()
        self.assertEqual(self.order.order_line.qty_to_invoice, 2)
        bill = self._edi_bill("INV-RECEIVED")
        bill._link_bill_origin_to_purchase_orders()
        lines = bill.invoice_line_ids.filtered(lambda line: line.display_type == "product")
        self.assertEqual(lines.purchase_line_id, self.order.order_line)
        self.assertEqual(lines.mapped("quantity"), [2.0])
        self.assertEqual(bill.ref, "INV-RECEIVED")

    def test_fully_invoiced_order_keeps_document_lines(self):
        picking = self.order.picking_ids
        picking.move_ids.quantity = 2
        picking.button_validate()
        first = self._edi_bill("INV-FIRST")
        first._link_bill_origin_to_purchase_orders()
        first.invoice_date = "2026-12-07"
        first.action_post()
        self.assertEqual(self.order.order_line.qty_to_invoice, 0)
        second = self._edi_bill("INV-SECOND")
        second._link_bill_origin_to_purchase_orders()
        lines = second.invoice_line_ids.filtered(lambda line: line.display_type == "product")
        self.assertEqual(lines.mapped("quantity"), [2.0])
        self.assertFalse(lines.purchase_line_id)
        self.assertEqual(second.ref, "INV-SECOND")
