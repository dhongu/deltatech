# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestInvoicePickingCoverage(TransactionCase):
    """The to invoice flag of a transfer follows the cumulative invoiced quantities."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Coverage Partner"})
        cls.product_a = cls.env["product.product"].create(
            {"name": "Test Coverage A", "is_storable": True, "list_price": 100.0}
        )
        cls.product_b = cls.env["product.product"].create(
            {"name": "Test Coverage B", "is_storable": True, "list_price": 50.0}
        )
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        for product in cls.product_a | cls.product_b:
            cls.env["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, 100.0)

    def _sale_order(self, products):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": p.id, "product_uom_qty": 10.0}) for p in products],
            }
        )
        order.action_confirm()
        return order

    def _validate(self, picking):
        picking.move_ids.quantity = 10.0
        picking.move_ids.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertTrue(picking.to_invoice)

    def _invoice(self, order, quantities, move_type="out_invoice"):
        """Invoice the order lines with the given quantities, in the given order, as _create_invoices does."""
        invoice = self.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": self.partner.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "quantity": qty,
                            "price_unit": product.list_price,
                            "sale_line_ids": [
                                (6, 0, order.order_line.filtered(lambda sl, p=product: sl.product_id == p).ids)
                            ],
                        },
                    )
                    for product, qty in quantities
                ],
            }
        )
        invoice.update_pickings()
        return invoice

    def test_partial_line_not_cleared_by_full_line(self):
        for quantities in (
            [(self.product_a, 5.0), (self.product_b, 10.0)],
            [(self.product_b, 10.0), (self.product_a, 5.0)],
        ):
            order = self._sale_order(self.product_a | self.product_b)
            picking = order.picking_ids
            self._validate(picking)
            invoice = self._invoice(order, quantities)
            self.assertEqual(picking.account_move_id, invoice)
            self.assertTrue(picking.to_invoice, "Product A is only half invoiced")

    def test_sequential_partial_invoices(self):
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        self._validate(picking)
        self._invoice(order, [(self.product_a, 5.0)])
        self.assertTrue(picking.to_invoice)
        invoice_2 = self._invoice(order, [(self.product_a, 5.0)])
        self.assertEqual(picking.account_move_id, invoice_2)
        self.assertFalse(picking.to_invoice, "The two invoices cover the whole delivery")

    def test_cancelled_invoice_reset_to_draft_relinks_picking(self):
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        self._validate(picking)
        invoice = self._invoice(order, [(self.product_a, 10.0)])
        self.assertFalse(picking.to_invoice)
        invoice.button_cancel()
        self.assertTrue(picking.to_invoice)
        self.assertFalse(picking.account_move_id)
        invoice.button_draft()
        self.assertEqual(picking.account_move_id, invoice)
        self.assertFalse(picking.to_invoice)

    def test_batch_keeps_partially_invoiced_picking(self):
        Batch = self.env["stock.picking.batch"]
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        # the batch is formed before validation: _sanity_check refuses done transfers
        batch = Batch.create({"picking_ids": [(6, 0, picking.ids)]})
        self._validate(picking)
        self.assertEqual(batch.state, "done")
        self._invoice(order, [(self.product_a, 5.0)])
        self.assertTrue(picking.account_move_id)
        self.assertTrue(picking.to_invoice)

        batch.invalidate_recordset(["invoiced"])
        self.assertFalse(batch.invoiced)
        self.assertIn(batch, Batch.search([("invoiced", "=", False)]))
        self.assertNotIn(batch, Batch.search([("invoiced", "=", True)]))
        action = batch.action_create_invoice()
        self.assertEqual(action["context"]["picking_ids"], picking.ids)

    def _return(self, picking, qty):
        """Return qty of the delivery, as the return wizard does: the demand of the return is qty (#4199).

        _create_return copies the whole delivered demand; validating less than that would ask for a backorder.
        """
        return_picking = picking._create_return()
        return_picking.move_ids.product_uom_qty = qty
        return_picking.move_ids.quantity = qty
        return_picking.move_ids.picked = True
        action = return_picking.button_validate()
        self.assertNotIsInstance(action, dict, "A return of its whole demand needs no backorder confirmation")
        self.assertEqual(return_picking.state, "done")
        self.assertEqual(return_picking.move_ids.quantity, qty)
        return return_picking

    def test_return_before_invoice(self):
        # delivered 10, returned 4, invoiced the net 6: nothing is left to invoice
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        self._validate(picking)
        return_picking = self._return(picking, 4.0)
        invoice = self._invoice(order, [(self.product_a, 6.0)])
        self.assertEqual(picking.account_move_id, invoice)
        self.assertFalse(picking.to_invoice)
        self.assertFalse(return_picking.to_invoice)

    def test_return_to_refund(self):
        # delivered and invoiced 10, then returned 4: the return is to refund until the credit note
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        self._validate(picking)
        invoice = self._invoice(order, [(self.product_a, 10.0)])
        invoice.action_post()
        self.assertFalse(picking.to_invoice)
        return_picking = self._return(picking, 4.0)
        self.assertFalse(return_picking.account_move_id, "The return is not invoiced by the delivery invoice")
        self.assertTrue(return_picking.to_invoice)
        refund = self._invoice(order, [(self.product_a, 4.0)], move_type="out_refund")
        self.assertEqual(return_picking.account_move_id, refund)
        self.assertFalse(return_picking.to_invoice, "The credit note covers the return")
        self.assertEqual(picking.account_move_id, invoice, "The delivery keeps its invoice")
        self.assertFalse(picking.to_invoice)

    def test_partial_vendor_bill(self):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.product_a.id, "product_qty": 10.0, "price_unit": 60.0})],
            }
        )
        order.button_confirm()
        receipt = order.picking_ids
        self._validate(receipt)
        for qty, still_to_bill in ((4.0, True), (6.0, False)):
            bill = self.env["account.move"].create(
                {
                    "move_type": "in_invoice",
                    "partner_id": self.partner.id,
                    "invoice_date": "2026-11-03",
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "product_id": self.product_a.id,
                                "quantity": qty,
                                "price_unit": 60.0,
                                "purchase_line_id": order.order_line.id,
                            },
                        )
                    ],
                }
            )
            # the billed quantity of the purchase line counts the bill once it is posted
            bill.action_post()
            bill.update_pickings()
            self.assertEqual(receipt.account_move_id, bill)
            self.assertEqual(receipt.to_invoice, still_to_bill)

    def test_backorder_does_not_inherit_to_invoice(self):
        """A partial delivery with backorder: the backorder is not flagged to invoice (#3915)."""
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        picking.move_ids.quantity = 6.0
        picking.move_ids.picked = True
        action = picking.button_validate()
        # the backorder wizard is returned, nothing validated yet
        self.assertEqual(picking.state, "assigned")
        self.assertFalse(picking.to_invoice)
        wizard = (
            self.env["stock.backorder.confirmation"]
            .with_context(**action["context"])
            .create({"pick_ids": [(6, 0, picking.ids)]})
        )
        wizard.process()
        self.assertEqual(picking.state, "done")
        self.assertTrue(picking.to_invoice)
        backorder = order.picking_ids - picking
        self.assertEqual(len(backorder), 1)
        self.assertFalse(backorder.to_invoice)

    def test_return_backorder_wizard_does_not_flag(self):
        """A partial return left in the backorder wizard is not flagged to invoice (#4202)."""
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        self._validate(picking)
        return_picking = picking._create_return()
        return_picking.move_ids.product_uom_qty = 3.0
        return_picking.move_ids.quantity = 2.0
        return_picking.move_ids.picked = True
        action = return_picking.button_validate()
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")
        self.assertNotEqual(return_picking.state, "done")
        self.assertFalse(return_picking.to_invoice)

    def test_revalidate_done_keeps_invoiced_flag(self):
        """Validating again an invoiced done transfer does not flag it to invoice again (#4202)."""
        order = self._sale_order(self.product_a)
        picking = order.picking_ids
        self._validate(picking)
        invoice = self._invoice(order, [(self.product_a, 10.0)])
        self.assertEqual(picking.account_move_id, invoice)
        self.assertFalse(picking.to_invoice)
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertFalse(picking.to_invoice)
        self.assertEqual(picking.account_move_id, invoice)
