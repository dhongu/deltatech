# ©  2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _prepare_invoice_line(self, **optional_values):
        invoice_line = super()._prepare_invoice_line(**optional_values)
        invoice_original_qty = invoice_line["quantity"]
        if "picking_ids" in self.env.context:
            # search moves from current pickings and current sale order line
            domain = [
                ("sale_line_id", "=", self.id),
                ("picking_id", "in", self.env.context["picking_ids"]),
            ]
            moves = self.env["stock.move"].search(domain)
            if moves:
                # update quantity with move quantity
                # move quantities are in the move unit; the invoice line keeps the sale line unit
                qty = 0.0
                for move in moves:
                    move_qty = move.uom_id._compute_quantity(
                        move.quantity, self.product_uom_id, rounding_method="HALF-UP"
                    )
                    if move.picking_id.picking_type_code == "outgoing":
                        qty += move_qty
                    elif move.picking_id.picking_type_code == "incoming":
                        qty -= move_qty
                    else:
                        raise UserError(
                            self.env._("You cannot invoice this type of transfer: %s", move.picking_id.name)
                        )
                # never invoice more than is still to invoice on the line, and never in the opposite
                # direction: a return already credited must not refund the outstanding quantity of a
                # replacement delivery (and vice versa)
                precision = self.env["decimal.precision"].precision_get("Product Unit")
                if float_is_zero(invoice_original_qty, precision_digits=precision) or qty * invoice_original_qty < 0:
                    qty = 0.0
                elif float_compare(abs(qty), abs(invoice_original_qty), precision_digits=precision) > 0:
                    qty = invoice_original_qty
                invoice_line.update({"quantity": qty})
                return invoice_line
            else:
                # update quantity with 0 (lines will be deleted)
                product_id = self.env["product.product"].browse(invoice_line["product_id"])
                if product_id.type == "consu" and product_id.is_storable is True:
                    invoice_line.update({"quantity": 0})
                return invoice_line
        else:
            return invoice_line


class SaleOrder(models.Model):
    _inherit = "sale.order"

    force_invoice_order = fields.Boolean()

    def _create_invoices(self, *args, **kwargs):
        for order in self:
            if order.force_invoice_order:
                order._force_lines_to_invoice_policy_order()

        moves = super()._create_invoices(*args, **kwargs)
        # delete qty=0 lines
        if "picking_ids" in self.env.context:
            for line in moves.line_ids.filtered(lambda ml: ml.display_type == "product"):
                if line.quantity == 0.0:
                    line.with_context(check_move_validity=False).unlink()
            # the selected transfers have nothing left to invoice: refuse instead of leaving empty documents
            empty_moves = moves.filtered(lambda m: not m.line_ids.filtered(lambda ml: ml.display_type == "product"))
            if empty_moves:
                pickings = self.env["stock.picking"].browse(self.env.context["picking_ids"])
                raise UserError(
                    self.env._(
                        "The selected transfers have nothing left to invoice: %s",
                        ", ".join(pickings.mapped("name")),
                    )
                )
        moves.update_pickings()
        return moves
