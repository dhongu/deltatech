# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _match_purchase_orders(self, po_references, partner_id, amount_total, from_ocr, timeout):
        """Do not link an electronic bill to orders that have nothing to invoice yet.

        A bill received by EDI (e.g. the Romanian SPV) is matched to its purchase order
        on the ordered quantities, then its lines are replaced by the order lines at the
        quantity still to invoice. On an order billed on received quantities whose
        receipt (or dropship transfer) is not validated yet, that quantity is zero: the
        bill would lose every line of the document and stay as an empty draft, and the
        order would then read as invoiced. The bill keeps the lines of the document
        instead, and is linked to the order later, by hand or by the order's import.
        """
        method, po_lines, inv_lines = super()._match_purchase_orders(
            po_references, partner_id, amount_total, from_ocr, timeout
        )
        if method == "no_match" or not po_lines:
            return method, po_lines, inv_lines
        order_lines = po_lines.order_id.order_line.filtered(lambda line: not line.display_type)
        if all(line.product_uom_id.is_zero(line.qty_to_invoice) for line in order_lines):
            return "no_match", self.env["purchase.order.line"], None
        return method, po_lines, inv_lines

    def _find_and_set_purchase_orders(self, po_references, partner_id, amount_total, from_ocr=False, timeout=10):
        """Keep the supplier's invoice number when the bill takes the order lines.

        Completing the bill from the order writes the order's vendor reference over
        ``ref``, which the electronic document had filled with the invoice number; the
        number is what later imports use to find the bill again.
        """
        ref = self.ref
        res = super()._find_and_set_purchase_orders(
            po_references, partner_id, amount_total, from_ocr=from_ocr, timeout=timeout
        )
        if ref and not self.ref:
            self.ref = ref
        return res
