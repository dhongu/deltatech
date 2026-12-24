# ©  2015-2018 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import models
from odoo.tools.float_utils import float_compare
from odoo.tools.safe_eval import safe_eval


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def action_view_invoice(self, invoices=False):
        action = super().action_view_invoice(invoices)
        invoice_type = "in_invoice"
        notice = self.env.context.get("notice", False)
        for purchase in self:
            for line in purchase.order_line:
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

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line(move)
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
