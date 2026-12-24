# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, fields
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestInvoiceBalance(AccountTestInvoicingCommon):
    """The documents made from an order line get the same amounts as the ones entered by hand."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.foreign_currency = cls.setup_other_currency("EUR", rates=[("2016-01-01", 2.0)])
        cls.service = cls.env["product.product"].create(
            {
                "name": "Refund Service",
                "type": "service",
                "purchase_method": "purchase",
                "supplier_taxes_id": [Command.clear()],
            }
        )

    def _create_order(self, currency, discount=0.0):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.partner_a.id,
                "currency_id": currency.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.service.id,
                            "product_qty": 10,
                            "price_unit": 100,
                            "discount": discount,
                            "tax_ids": [Command.clear()],
                        }
                    )
                ],
            }
        )
        order.button_confirm()
        return order

    def _create_refund(self, order):
        """Vendor credit note for the 3 units invoiced in excess."""
        order.action_create_invoice()
        order.order_line.product_qty = 7
        refund = self.env["account.move"].create(
            {
                "move_type": "in_refund",
                "partner_id": self.partner_a.id,
                "currency_id": order.currency_id.id,
                "invoice_date": fields.Date.today(),
            }
        )
        vals = order.order_line._prepare_account_move_line(move=refund)
        refund.write({"invoice_line_ids": [Command.create(vals)]})
        return refund

    def test_refund_company_currency(self):
        refund = self._create_refund(self._create_order(self.company_data["currency"]))
        self.assertRecordValues(
            refund.invoice_line_ids,
            [{"quantity": 3.0, "price_subtotal": 300.0, "amount_currency": -300.0, "balance": -300.0}],
        )
        self.assertRecordValues(refund, [{"amount_total": 300.0, "amount_total_signed": 300.0}])

    def test_refund_foreign_currency_with_discount(self):
        refund = self._create_refund(self._create_order(self.foreign_currency, discount=10.0))
        self.assertRecordValues(
            refund.invoice_line_ids,
            [{"quantity": 3.0, "price_subtotal": 270.0, "amount_currency": -270.0, "balance": -135.0}],
        )
        self.assertRecordValues(refund, [{"amount_total": 270.0, "amount_total_signed": 135.0}])

    def test_bill_foreign_currency(self):
        order = self._create_order(self.foreign_currency)
        order.action_create_invoice()
        bill = order.invoice_ids
        self.assertRecordValues(
            bill.invoice_line_ids,
            [{"quantity": 10.0, "price_subtotal": 1000.0, "amount_currency": 1000.0, "balance": 500.0}],
        )
        self.assertRecordValues(bill, [{"move_type": "in_invoice", "amount_total": 1000.0}])

    def test_select_order_on_refund_form(self):
        """The purchase order chosen on the credit note form fills it with positive amounts."""
        order = self._create_order(self.foreign_currency)
        order.action_create_invoice()
        order.order_line.product_qty = 7
        with Form(self.env["account.move"].with_context(default_move_type="in_refund")) as refund_form:
            refund_form.partner_id = self.partner_a
            refund_form.invoice_date = fields.Date.today()
            refund_form.purchase_id = order
        refund = refund_form.save()
        self.assertRecordValues(refund, [{"move_type": "in_refund", "amount_total": 300.0}])
        self.assertRecordValues(
            refund.invoice_line_ids,
            [{"quantity": 3.0, "amount_currency": -300.0, "balance": -150.0}],
        )

    def test_select_order_with_section_and_note(self):
        """The section and the note of the order have no unit of measure and are copied as they are."""
        order = self._create_order(self.company_data["currency"])
        order.order_line = [
            Command.create({"display_type": "line_section", "name": "Section", "product_qty": 0, "sequence": 1}),
            Command.create({"display_type": "line_note", "name": "Note", "product_qty": 0, "sequence": 20}),
        ]
        service_line = order.order_line.filtered("product_id")
        order.action_create_invoice()
        service_line.product_qty = 7
        with Form(self.env["account.move"].with_context(default_move_type="in_refund")) as refund_form:
            refund_form.partner_id = self.partner_a
            refund_form.invoice_date = fields.Date.today()
            refund_form.purchase_id = order
        refund = refund_form.save()
        self.assertRecordValues(refund, [{"move_type": "in_refund", "amount_total": 300.0}])
        self.assertEqual(
            sorted(refund.invoice_line_ids.mapped("display_type")), ["line_note", "line_section", "product"]
        )

    def test_nothing_to_refund(self):
        """An order without excess gives a zero line, not the amount still to invoice."""
        order = self._create_order(self.company_data["currency"])
        refund = self.env["account.move"].create({"move_type": "in_refund", "partner_id": self.partner_a.id})
        vals = order.order_line._prepare_account_move_line(move=refund)
        refund.write({"invoice_line_ids": [Command.create(vals)]})
        self.assertRecordValues(refund.invoice_line_ids, [{"quantity": 0.0, "balance": 0.0}])

    def test_order_line_on_existing_foreign_currency_bill(self):
        order = self._create_order(self.foreign_currency)
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.partner_a.id,
                "currency_id": self.foreign_currency.id,
                "invoice_date": fields.Date.today(),
            }
        )
        vals = order.order_line._prepare_account_move_line(move=bill)
        bill.write({"invoice_line_ids": [Command.create(vals)]})
        self.assertRecordValues(
            bill.invoice_line_ids,
            [{"quantity": 10.0, "price_subtotal": 1000.0, "amount_currency": 1000.0, "balance": 500.0}],
        )
        self.assertRecordValues(bill, [{"amount_total": 1000.0}])

    def test_create_bill_switches_to_refund_in_foreign_currency(self):
        """Create Bill on an order invoiced in excess ends in a vendor credit note."""
        order = self._create_order(self.foreign_currency)
        order.action_create_invoice()
        bill = order.invoice_ids
        order.order_line.product_qty = 7
        order.action_create_invoice()
        refund = order.invoice_ids - bill
        self.assertRecordValues(refund, [{"move_type": "in_refund", "amount_total": 300.0}])
        self.assertRecordValues(
            refund.invoice_line_ids,
            [{"quantity": 3.0, "amount_currency": -300.0, "balance": -150.0}],
        )
