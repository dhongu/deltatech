# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def receipt_to_stock(self):
        for purchase_order in self:
            for picking in purchase_order.picking_ids:
                if picking.state == "confirmed":
                    picking.action_assign()
                    if picking.state != "assigned":
                        raise UserError(self.env._("The stock transfer cannot be validated!"))
                if picking.state == "assigned":
                    picking.write(
                        {
                            "notice": False,
                            "origin": purchase_order.partner_ref or purchase_order.name,
                        }
                    )
                    # with `stock.propagate_uom` set, a quantity below the rounding of the product UoM
                    # (1 g of a product kept in kg) is not reserved: set it, else the receipt stays open
                    for move in picking.move_ids:
                        if move.product_uom_qty > 0 and move.product_qty == 0:
                            move._set_quantity_done(move.product_uom_qty)
                    picking.move_ids.picked = True
                    # pentru a se prelua data din comanda de achizitie
                    picking.with_context(force_period_date=purchase_order.date_order)._action_done()

    def action_button_confirm_to_invoice(self):
        self.ensure_one()
        if self.state in ("draft", "sent"):
            self.button_confirm()  # confirma comanda
        if self.state != "purchase":
            # de ex. comanda a ramas "to approve" (aprobare dubla)
            state_label = dict(self._fields["state"]._description_selection(self.env)).get(self.state, self.state)
            raise UserError(
                self.env._(
                    "The purchase order %(name)s could not be confirmed (status: %(state)s). "
                    "It may need approval by a manager before it can be received and billed.",
                    name=self.name,
                    state=state_label,
                )
            )

        self.receipt_to_stock()

        pending_pickings = self.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))
        if pending_pickings:
            raise UserError(
                self.env._(
                    "The receipts %(pickings)s of the purchase order %(name)s could not be validated.",
                    pickings=", ".join(pending_pickings.mapped("name")),
                    name=self.name,
                )
            )

        if self.invoice_status != "to invoice":
            raise UserError(self.env._("There is nothing to bill on the purchase order %s.", self.name))

        action = self.action_create_invoice()

        return action

    def action_button_confirm_notice(self):
        picking_ids = self.env["stock.picking"]
        for picking in self.picking_ids:
            if picking.state == "assigned":
                picking.write({"notice": True})
                picking_ids |= picking

        if not picking_ids:
            return

        result = self.action_view_picking()

        return result
