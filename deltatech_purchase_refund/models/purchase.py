# ©  2015-2018 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import Command, models
from odoo.tools.float_utils import float_compare, float_is_zero
from odoo.tools.safe_eval import safe_eval


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def action_create_invoice(self, attachment_ids=False):
        """Make a vendor bill and a vendor credit note for the orders with quantities of both signs.

        The standard method makes one document for each vendor and only switches it to a credit note when its
        total is negative. It is called here twice for the mixed orders: each call keeps the quantities of one
        sign, so the sign is changed only once, by the standard method.
        """
        # the attached file is one document of the vendor: it stays on one document
        groups = [] if attachment_ids else self._get_split_refund_groups()
        if not groups:
            return super().action_create_invoice(attachment_ids=attachment_ids)

        moves = self.env["account.move"]
        others = self
        for to_bill, to_refund in groups:
            others -= to_bill | to_refund
            bill = to_bill._create_split_document("bill")
            refund = to_refund._create_split_document("refund")
            moves |= bill | refund
            bill._message_post_split_refund(refund)
            refund._message_post_split_refund(bill)
        if others:
            previous = others.order_line.invoice_lines.move_id
            super(PurchaseOrder, others).action_create_invoice()
            moves |= others.order_line.invoice_lines.move_id - previous
        return self.action_view_invoice(moves)

    def _get_split_refund_groups(self):
        """Orders that need two documents, grouped as the standard method groups them on a bill.

        :return: list of (orders with something to bill, orders with something to refund)
        """
        precision = self.env["decimal.precision"].precision_get("Product Unit")
        groups = {}
        for order in self.filtered("company_id.purchase_split_refund"):
            order = order.with_company(order.company_id)
            vals = order._prepare_invoice()
            key = (vals.get("company_id"), vals.get("partner_id"), vals.get("currency_id"))
            group = groups.setdefault(
                key,
                {"bill": self.browse(), "refund": self.browse(), "goods": False, "to_bill": 0.0, "to_refund": 0.0},
            )
            for line in order.order_line.filtered(lambda line: not line.display_type):
                line_vals = line._prepare_account_move_line()
                quantity = line_vals["quantity"]
                if float_is_zero(quantity, precision_digits=precision):
                    continue
                amount = quantity * line_vals["price_unit"] * (1 - (line_vals.get("discount") or 0.0) / 100)
                if line._is_split_refund_line(quantity):
                    group["refund"] |= order
                    group["to_refund"] += amount
                    continue
                group["bill"] |= order
                group["goods"] = group["goods"] or not line.is_downpayment
                group["to_bill"] += amount
        # When the advance or the rebates change the sign of a side, that side alone would be a document of
        # the other type: keep the single document of the standard method.
        return [
            (group["bill"], group["refund"])
            for group in groups.values()
            if group["refund"] and group["goods"] and group["to_bill"] >= 0 and group["to_refund"] <= 0
        ]

    def _create_split_document(self, side):
        """Create the bill or the credit note of the orders, only with the lines of that side."""
        previous = self.order_line.invoice_lines.move_id
        # A purchase user may create bills, but may not delete journal items: switching a document to a credit
        # note replaces its tax lines, and the lines of the other document are removed.
        self.env["account.move"].check_access("create")
        orders = self.sudo().with_context(purchase_refund_side=side)
        super(PurchaseOrder, orders).action_create_invoice()
        move = self.order_line.invoice_lines.move_id - previous
        move.sudo()._remove_empty_purchase_lines()
        if side == "refund":
            # a return without value has a zero total, which the standard method does not switch
            for refund in move.sudo().filtered(lambda move: move.move_type == "in_invoice"):
                refund.action_switch_move_type()
                refund.write(
                    {
                        "invoice_line_ids": [
                            Command.update(line.id, {"quantity": -line.quantity})
                            for line in refund.invoice_line_ids.filtered(lambda line: line.display_type == "product")
                        ]
                    }
                )
        return move

    def action_view_invoice(self, invoices=False):
        action = super().action_view_invoice(invoices)
        invoice_type = "in_invoice"
        notice = self.env.context.get("notice", False)
        for purchase in self:
            # the advance is deducted from the next bill: it is not a return
            for line in purchase.order_line.filtered(lambda line: not line.is_downpayment):
                if line.product_id.purchase_method == "purchase":
                    qty = line.product_qty - line.qty_invoiced
                else:
                    qty = line.qty_received - line.qty_invoiced
                if qty < 0:
                    invoice_type = "in_refund"
            if isinstance(action["context"], str):
                action["context"] = safe_eval(action["context"])
            action["context"]["default_move_type"] = invoice_type
            action["context"]["default_invoice_date"] = purchase.date_planned

            if "l10n_ro_notice" in purchase.picking_ids._fields:
                if not notice:
                    for picking in purchase.picking_ids:
                        notice = notice or picking.l10n_ro_notice

        action["context"]["notice"] = notice

        return action


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def _is_split_refund_line(self, quantity):
        """The advance deducted from the bill has a negative quantity too, but it is not a return."""
        self.ensure_one()
        return quantity < 0 and not self.is_downpayment

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line(move)
        side = self.env.context.get("purchase_refund_side")
        if side and not move and not self.display_type:
            if self._is_split_refund_line(res["quantity"]) != (side == "refund"):
                # the line belongs to the other document
                res["quantity"] = 0.0
                res["balance"] = 0.0
        # sections, notes and some down payments have no unit of measure: they keep the standard quantity
        if move and move.move_type == "in_refund" and self.product_uom_id:
            if self.product_id.purchase_method == "purchase":
                qty = self.qty_invoiced - self.product_qty
            else:
                qty = self.qty_invoiced - self.qty_received
            if float_compare(qty, 0.0, precision_rounding=self.product_uom_id.rounding) <= 0:
                qty = 0.0
            res["quantity"] = qty
        if move:
            # purchase_stock computes the balance from the quantity to invoice of the order line.
            # Written on an existing document it is kept as it is, whatever the quantity set above,
            # and the amount in foreign currency stays zero: let the accounting compute both.
            res.pop("balance", None)
        return res
