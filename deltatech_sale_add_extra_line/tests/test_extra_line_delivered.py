# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestExtraLineDelivered(TransactionCase):
    """A service extra line (deposit, fee) is delivered and invoiced together with its main line."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Customer"})
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        # the unit of measure of an order line is shown only to the users of units of measure
        cls.env.user.group_ids |= cls.env.ref("uom.group_uom")
        # invoiced on ordered quantities on purpose: the extra line must still follow the
        # deliveries of its main line, not its own policy
        cls.deposit = cls.env["product.product"].create(
            {
                "name": "Deposit",
                "type": "service",
                "list_price": 0.5,
                "invoice_policy": "order",
                "uom_id": cls.uom_unit.id,
            }
        )
        # a manually delivered product, so that the test does not depend on sale_stock
        cls.bottle = cls.env["product.product"].create(
            {
                "name": "Bottle",
                "type": "service",
                "list_price": 10.0,
                "invoice_policy": "delivery",
                "uom_id": cls.uom_unit.id,
                "uom_ids": [(6, 0, cls.uom_dozen.ids)],
                "extra_product_id": cls.deposit.id,
            }
        )

    def _new_order(self, qty, uom):
        so_form = Form(self.env["sale.order"])
        so_form.partner_id = self.partner
        with so_form.order_line.new() as so_line:
            so_line.product_id = self.bottle
            so_line.product_uom_id = uom
            so_line.product_uom_qty = qty
        return so_form.save()

    def _lines(self, order):
        main_line = order.order_line.filtered(lambda li: li.product_id == self.bottle)
        extra_line = order.order_line.filtered(lambda li: li.product_id == self.deposit)
        return main_line, extra_line

    def _invoice_line(self, invoice):
        return invoice.invoice_line_ids.filtered(lambda li: li.product_id == self.deposit)

    def test_extra_qty_converted_to_product_unit(self):
        order = self._new_order(20, self.uom_dozen)
        main_line, extra_line = self._lines(order)
        self.assertEqual(extra_line.extra_main_line_id, main_line)
        self.assertEqual(extra_line.product_uom_qty, 240)
        self.assertAlmostEqual(extra_line.price_subtotal, 120.0)

        with Form(order) as so_form, so_form.order_line.edit(0) as so_line:
            so_line.product_uom_qty = 10
        self.assertEqual(extra_line.product_uom_qty, 120)

    def test_extra_percent_price_in_product_unit(self):
        self.bottle.extra_percent = 10
        order = self._new_order(20, self.uom_dozen)
        _main_line, extra_line = self._lines(order)
        # 10 per bottle is 120 per dozen: 10% of the price of one bottle, for each bottle
        self.assertAlmostEqual(extra_line.price_unit, 1.0)
        self.assertAlmostEqual(extra_line.price_subtotal, 240.0)

    def test_partial_delivery_invoice_and_return(self):
        order = self._new_order(20, self.uom_dozen)
        order.action_confirm()
        main_line, extra_line = self._lines(order)
        self.assertEqual(extra_line.qty_delivered_method, "extra_line")
        self.assertEqual(extra_line.qty_to_invoice, 0)

        main_line.qty_delivered = 5
        self.assertEqual(extra_line.qty_delivered, 60)
        self.assertEqual(extra_line.qty_to_invoice, 60)
        invoice = order._create_invoices()
        self.assertEqual(self._invoice_line(invoice).quantity, 60)
        self.assertAlmostEqual(self._invoice_line(invoice).price_subtotal, 30.0)
        invoice.action_post()
        self.assertEqual(extra_line.qty_to_invoice, 0)

        main_line.qty_delivered = 20
        self.assertEqual(extra_line.qty_to_invoice, 180)
        invoice = order._create_invoices()
        self.assertEqual(self._invoice_line(invoice).quantity, 180)
        invoice.action_post()

        # 2 dozen returned: the credit note takes back their deposit
        main_line.qty_delivered = 18
        self.assertEqual(extra_line.qty_delivered, 216)
        self.assertEqual(extra_line.qty_to_invoice, -24)
        refund = order._create_invoices(final=True)
        self.assertEqual(refund.move_type, "out_refund")
        self.assertEqual(self._invoice_line(refund).quantity, 24)
        self.assertAlmostEqual(self._invoice_line(refund).price_subtotal, 12.0)
        self.assertEqual(extra_line.qty_to_invoice, 0)

    def test_main_line_invoiced_on_order(self):
        self.bottle.invoice_policy = "order"
        order = self._new_order(3, self.uom_unit)
        order.action_confirm()
        _main_line, extra_line = self._lines(order)
        self.assertEqual(extra_line.qty_to_invoice, 3)

    def test_goods_extra_line_keeps_own_delivery(self):
        self.deposit.type = "consu"
        order = self._new_order(3, self.uom_unit)
        order.action_confirm()
        _main_line, extra_line = self._lines(order)
        self.assertNotEqual(extra_line.qty_delivered_method, "extra_line")
