# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestExtraLineReceived(TransactionCase):
    """A service extra line (deposit, fee) is received and billed together with its main line."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        # the unit of measure of an order line is shown only to the users of units of measure
        cls.env.user.group_ids |= cls.env.ref("uom.group_uom")
        # billed on ordered quantities on purpose: the extra line must still follow the
        # receipts of its main line, not its own control policy
        cls.deposit = cls.env["product.product"].create(
            {
                "name": "Deposit",
                "type": "service",
                "standard_price": 0.5,
                "purchase_method": "purchase",
                "uom_id": cls.uom_unit.id,
                "seller_ids": [(0, 0, {"partner_id": cls.vendor.id, "price": 0.5})],
            }
        )
        # a manually received product, so that the test does not depend on purchase_stock
        cls.bottle = cls.env["product.product"].create(
            {
                "name": "Bottle",
                "type": "service",
                "standard_price": 8.0,
                "purchase_method": "receive",
                "uom_id": cls.uom_unit.id,
                "uom_ids": [(6, 0, cls.uom_dozen.ids)],
                "extra_product_id": cls.deposit.id,
            }
        )

    def _new_order(self, qty, uom):
        po_form = Form(self.env["purchase.order"])
        po_form.partner_id = self.vendor
        with po_form.order_line.new() as po_line:
            po_line.product_id = self.bottle
            po_line.uom_id = uom
            po_line.product_qty = qty
        return po_form.save()

    def _lines(self, order):
        main_line = order.order_line.filtered(lambda li: li.product_id == self.bottle)
        extra_line = order.order_line.filtered(lambda li: li.product_id == self.deposit)
        return main_line, extra_line

    def _bill_line(self, order):
        bill = order.invoice_ids.sorted("id")[-1:]
        return bill.invoice_line_ids.filtered(lambda li: li.product_id == self.deposit)

    def test_extra_qty_converted_to_product_unit(self):
        order = self._new_order(10, self.uom_dozen)
        main_line, extra_line = self._lines(order)
        self.assertEqual(extra_line.extra_main_line_id, main_line)
        self.assertEqual(extra_line.product_qty, 120)

        main_line.product_qty = 5
        self.assertEqual(extra_line.product_qty, 60)

    def test_partial_receipt_and_bill(self):
        order = self._new_order(10, self.uom_dozen)
        order.button_confirm()
        main_line, extra_line = self._lines(order)
        self.assertEqual(extra_line.qty_received_method, "extra_line")
        self.assertEqual(extra_line.qty_to_invoice, 0)

        main_line.qty_received = 4
        self.assertEqual(extra_line.qty_received, 48)
        self.assertEqual(extra_line.qty_to_invoice, 48)
        order.action_create_invoice()
        self.assertEqual(self._bill_line(order).quantity, 48)
        self.assertEqual(extra_line.qty_to_invoice, 0)

        main_line.qty_received = 10
        self.assertEqual(extra_line.qty_to_invoice, 72)

    def test_receive_button_with_extra_line(self):
        order = self._new_order(10, self.uom_dozen)
        order.button_confirm()
        main_line, extra_line = self._lines(order)
        # with purchase_stock, the button is replaced by the receipts
        with_stock = "move_ids" in self.env["purchase.order.line"]._fields
        self.assertEqual(order.show_receive_button, not with_stock)
        order.action_receive()
        self.assertEqual(main_line.qty_received, 10)
        self.assertEqual(extra_line.qty_received, 120)
        self.assertFalse(order.show_receive_button)

    def test_goods_extra_line_keeps_own_receipt(self):
        self.deposit.type = "consu"
        order = self._new_order(3, self.uom_unit)
        order.button_confirm()
        _main_line, extra_line = self._lines(order)
        self.assertNotEqual(extra_line.qty_received_method, "extra_line")
