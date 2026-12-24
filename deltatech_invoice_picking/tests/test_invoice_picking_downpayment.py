# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestInvoicePickingDownpayment(TransactionCase):
    """A down payment does not close the delivery: the to invoice flag follows the invoiced quantities."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Downpayment Partner"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test Downpayment Product", "is_storable": True, "list_price": 100.0}
        )
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.env["stock.quant"]._update_available_quantity(cls.product, warehouse.lot_stock_id, 100.0)

    def _delivered_order(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 10.0})],
            }
        )
        order.action_confirm()
        picking = order.picking_ids
        picking.move_ids.quantity = 10.0
        picking.move_ids.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertTrue(picking.to_invoice)
        return order, picking

    def _wizard_invoice(self, picking, method, amount=0.0):
        context = picking.action_create_invoice()["context"]
        wizard = (
            self.env["sale.advance.payment.inv"]
            .with_context(**context)
            .create({"advance_payment_method": method, "amount": amount})
        )
        wizard.create_invoices()
        return picking.sale_id.invoice_ids

    def test_downpayment_keeps_delivery_to_invoice(self):
        order, picking = self._delivered_order()
        invoice = self._wizard_invoice(picking, "percentage", 25.0)
        self.assertEqual(len(invoice), 1)
        self.assertTrue(picking.to_invoice, "The down payment does not invoice the delivered goods")

    def test_downpayment_then_delivered_invoice(self):
        order, picking = self._delivered_order()
        self._wizard_invoice(picking, "percentage", 25.0)
        invoices = self._wizard_invoice(picking, "delivered")
        regular = invoices.filtered(lambda i: any(not line.is_downpayment for line in i.invoice_line_ids))
        self.assertEqual(len(regular), 1)
        self.assertEqual(picking.account_move_id, regular)
        self.assertFalse(picking.to_invoice, "The delivered goods are fully invoiced")

    def test_full_invoice_closes_delivery(self):
        order, picking = self._delivered_order()
        invoice = self._wizard_invoice(picking, "delivered")
        self.assertEqual(picking.account_move_id, invoice)
        self.assertFalse(picking.to_invoice)

    def test_partial_invoice_created_with_picking_context(self):
        order, picking = self._delivered_order()
        invoice = (
            self.env["account.move"]
            .with_context(picking_ids=picking.ids)
            .create(
                {
                    "move_type": "out_invoice",
                    "partner_id": self.partner.id,
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "product_id": self.product.id,
                                "quantity": 4.0,
                                "price_unit": 100.0,
                                "sale_line_ids": [(6, 0, order.order_line.ids)],
                            },
                        )
                    ],
                }
            )
        )
        self.assertEqual(picking.account_move_id, invoice)
        self.assertTrue(picking.to_invoice, "Only 4 of 10 delivered units are invoiced")
