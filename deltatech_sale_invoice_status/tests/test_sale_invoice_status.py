# ©  2008-2024 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests.common import TransactionCase


class TestSaleInvoiceStatus(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Partner"})
        cls.product_consu = cls.env["product.product"].create(
            {
                "name": "Consumable Product",
                "type": "consu",
                "invoice_policy": "delivery",
            }
        )
        cls.product_service = cls.env["product.product"].create(
            {
                "name": "Service Product",
                "type": "service",
                "invoice_policy": "order",
            }
        )

    def test_invoice_status_with_delivery(self):
        # Create a sale order
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_consu.id,
                            "product_uom_qty": 10.0,
                        },
                    )
                ],
            }
        )
        sale_order.action_confirm()
        sale_line = sale_order.order_line[0]

        # Scenario 1: No delivery
        sale_line.qty_delivered = 0.0
        # The user wants _can_be_invoiced_alone to return False if no delivery exists
        # self.assertFalse(sale_line._can_be_invoiced_alone(), "Should not be able to invoice alone without delivery")

        # Scenario 2: With delivery
        sale_line.qty_delivered = 5.0
        self.assertTrue(sale_line._can_be_invoiced_alone(), "Should be able to invoice alone with delivery")

    def test_invoice_status_consu_and_service(self):
        # Create a sale order with both consu and service products
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_consu.id,
                            "product_uom_qty": 10.0,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_service.id,
                            "product_uom_qty": 1.0,
                        },
                    ),
                ],
            }
        )
        sale_order.action_confirm()
        consu_line = sale_order.order_line.filtered(lambda l: l.product_id.type == "consu")
        service_line = sale_order.order_line.filtered(lambda l: l.product_id.type == "service")

        # No delivery for consu
        # consu_line.qty_delivered = 0.0
        # self.assertFalse(
        #     consu_line._can_be_invoiced_alone(), "Consumable line without delivery should not be invoiceable alone"
        # )

        # The module changes the order status only: the standard hook keeps its answer for services,
        # because the discount wizard uses it too
        self.assertTrue(service_line._can_be_invoiced_alone(), "Service line keeps the standard answer")

        # Now deliver consu
        consu_line.qty_delivered = 5.0
        self.assertTrue(
            consu_line._can_be_invoiced_alone(), "Consumable line with delivery should be invoiceable alone"
        )

    def test_order_invoice_status(self):
        # Create a sale order with both consu and service products
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_consu.id,
                            "product_uom_qty": 10.0,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_service.id,
                            "product_uom_qty": 1.0,
                        },
                    ),
                ],
            }
        )
        sale_order.action_confirm()
        consu_line = sale_order.order_line.filtered(lambda l: l.product_id.type == "consu")
        service_line = sale_order.order_line.filtered(lambda l: l.product_id.type == "service")

        # No delivery for consu, but service is ordered prepaid (to invoice)
        consu_line.qty_delivered = 0.0

        # In default Odoo, service line is 'to invoice' and consu line is 'no' (if policy is delivered)
        # However, the requirement is "only when a delivered product exists, the invoice status will be to invoice"
        # This implies that as long as ANY consu line has NO delivery, the WHOLE order might be impacted.
        # Let's assume the user wants the order status to be 'no' if there's an undelivered consu line.

        # Check current status of lines
        self.assertEqual(service_line.invoice_status, "to invoice")
        self.assertEqual(consu_line.invoice_status, "no")

        # Now deliver consu
        consu_line.qty_delivered = 5.0
        # Now it should definitely be 'to invoice'
        self.assertEqual(sale_order.invoice_status, "to invoice")

    def test_order_invoice_status_only_service(self):
        # Only service product (ordered_prepaid)
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_service.id,
                            "product_uom_qty": 1.0,
                        },
                    )
                ],
            }
        )
        sale_order.action_confirm()
        self.assertEqual(
            sale_order.invoice_status, "to invoice", "Order with only service should be to invoice after confirmation"
        )

    def test_invoice_status_on_delivery(self):
        # Create a sale order with both consu and service products
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_consu.id,
                            "product_uom_qty": 10.0,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_service.id,
                            "product_uom_qty": 1.0,
                        },
                    ),
                ],
            }
        )
        sale_order.action_confirm()
        consu_line = sale_order.order_line.filtered(lambda l: l.product_id.type == "consu")
        service_line = sale_order.order_line.filtered(lambda l: l.product_id.type == "service")

        # Initially:
        # consu_line (delivered policy) should be 'no'
        # service_line (ordered policy) should be 'to invoice'
        self.assertEqual(consu_line.invoice_status, "no", "Consumable line should be 'no' initially")
        self.assertEqual(service_line.invoice_status, "to invoice", "Service line should be 'to invoice' initially")

        # Set delivered quantity for consumable line
        consu_line.qty_delivered = 5.0

        # Now:
        # consu_line should be 'to invoice'
        # service_line should still be 'to invoice'
        # order should be 'to invoice'
        self.assertEqual(
            consu_line.invoice_status, "to invoice", "Consumable line should be 'to invoice' after delivery"
        )
        self.assertEqual(service_line.invoice_status, "to invoice", "Service line should still be 'to invoice'")
        self.assertEqual(sale_order.invoice_status, "to invoice", "Order should be 'to invoice' after delivery")

    def _create_order(self, *products, confirm=True):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 10.0}) for product in products],
            }
        )
        if confirm:
            order.action_confirm()
        return order

    def test_mixed_order_waits_for_delivery(self):
        order = self._create_order(self.product_consu, self.product_service)
        self.assertEqual(order.invoice_status, "no")

        order.order_line[0].qty_delivered = 4.0
        self.assertEqual(order.invoice_status, "to invoice")

    def test_mixed_order_goods_on_ordered_quantities(self):
        self.product_consu.invoice_policy = "order"
        order = self._create_order(self.product_consu, self.product_service)
        self.assertEqual(order.invoice_status, "to invoice")

    def test_services_only_one_waits_for_delivery(self):
        service_delivery = self.env["product.product"].create(
            {"name": "Service on delivery", "type": "service", "invoice_policy": "delivery"}
        )
        order = self._create_order(self.product_service, service_delivery)
        self.assertEqual(order.invoice_status, "no")

    def test_delivery_line_does_not_make_order_invoiceable(self):
        """The native exclusion of the delivery line is still applied"""
        order = self._create_order(self.product_consu, self.product_service)
        order.order_line[1].is_delivery = True
        self.assertEqual(order.invoice_status, "no")

    def test_discount_on_all_lines_includes_services(self):
        order = self._create_order(self.product_consu, self.product_service, confirm=False)
        self.env["sale.order.discount"].create(
            {
                "sale_order_id": order.id,
                "discount_type": "sol_discount",
                "discount_percentage": 0.1,
            }
        ).action_apply_discount()
        self.assertEqual(order.order_line.mapped("discount"), [10.0, 10.0])
