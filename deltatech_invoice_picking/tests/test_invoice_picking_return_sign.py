# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestInvoicePickingReturnSign(TransactionCase):
    """A transfer is never invoiced opposite to the quantity still to invoice (#4200)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Return Sign Partner"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test Return Sign Product",
                "is_storable": True,
                "invoice_policy": "delivery",
                "list_price": 100.0,
                "taxes_id": [(5, 0, 0)],
            }
        )
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.env["stock.quant"]._update_available_quantity(cls.product, warehouse.lot_stock_id, 100.0)

    def _validate(self, picking, qty):
        picking.move_ids.quantity = qty
        picking.move_ids.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        return picking

    def _return(self, picking, qty):
        # as the return wizard does: the demand of the return is qty, so no backorder is asked (#4199)
        return_picking = picking._create_return()
        return_picking.move_ids.product_uom_qty = qty
        return self._validate(return_picking, qty)

    def _invoice_pickings(self, order, pickings):
        """Invoice from transfers as the wizard does (delivered quantities, refunds allowed)."""
        return order.with_context(picking_ids=pickings.ids)._create_invoices(final=True)

    def _replacement_scenario(self):
        """Deliver and invoice 10, return and credit 3, deliver 3 replacement units."""
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 10.0, "price_unit": 100.0})],
            }
        )
        order.action_confirm()
        line = order.order_line
        delivery = self._validate(order.picking_ids, 10.0)
        invoice = self._invoice_pickings(order, delivery)
        self.assertEqual(invoice.move_type, "out_invoice")
        invoice.action_post()

        old_return = self._return(delivery, 3.0)
        refund = self._invoice_pickings(order, old_return)
        self.assertEqual(refund.move_type, "out_refund")
        self.assertEqual(refund.invoice_line_ids.quantity, 3.0)
        refund.action_post()

        replacement = self._return(old_return, 3.0)
        self.assertEqual(replacement.picking_type_code, "outgoing")
        self.assertEqual(line.qty_delivered, 10.0)
        self.assertEqual(line.qty_invoiced, 7.0)
        self.assertEqual(line.qty_to_invoice, 3.0)
        return order, old_return, replacement

    def test_credited_return_does_not_refund_replacement(self):
        order, old_return, _replacement = self._replacement_scenario()
        self.assertEqual(
            order.order_line.with_context(picking_ids=old_return.ids)._prepare_invoice_line()["quantity"], 0.0
        )

        refunds_before = order.invoice_ids.filtered(lambda m: m.move_type == "out_refund")
        with self.assertRaises(UserError):
            self._invoice_pickings(order, old_return)
        self.assertEqual(order.invoice_ids.filtered(lambda m: m.move_type == "out_refund"), refunds_before)
        self.assertEqual(order.order_line.qty_to_invoice, 3.0)

    def test_replacement_delivery_is_invoiced(self):
        order, _old_return, replacement = self._replacement_scenario()
        invoice = self._invoice_pickings(order, replacement)
        self.assertEqual(invoice.move_type, "out_invoice")
        self.assertEqual(invoice.invoice_line_ids.quantity, 3.0)
        self.assertEqual(invoice.amount_total, 300.0)
