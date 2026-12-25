# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCustomerRate(TransactionCase):
    """Customer Rate on the invoice of a sales order in another currency."""

    @classmethod
    def _get_account(cls, account_type, code, **vals):
        account = cls.env["account.account"].search(
            [("company_ids", "in", cls.company.id), ("account_type", "=", account_type)], limit=1
        )
        return account or cls.env["account.account"].create(
            {"name": code, "code": code, "account_type": account_type, "company_ids": [(6, 0, cls.company.ids)], **vals}
        )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        income = cls._get_account("income", "XSALERATE")
        receivable = cls._get_account("asset_receivable", "XRECRATE", reconcile=True)
        payable = cls._get_account("liability_payable", "XPAYRATE", reconcile=True)
        # the order currency: any currency other than the company one
        eur = cls.env.ref("base.EUR")
        cls.order_currency = eur if eur != cls.company.currency_id else cls.env.ref("base.USD")
        cls.order_currency.active = True
        cls.today = fields.Date.context_today(cls.env.user)
        cls.yesterday = cls.today - timedelta(days=1)
        cls.order_currency.rate_ids.filtered(lambda r: r.company_id in (cls.company, cls.env["res.company"])).unlink()
        # Odoo 20: a rate applies from the day after its date
        # rate = order currency units for 1 company currency unit: 0.2 means 5.0 for 1, 0.25 means 4.0 for 1
        cls.env["res.currency.rate"].create(
            [
                {
                    "name": cls.yesterday,
                    "rate": 0.2,
                    "currency_id": cls.order_currency.id,
                    "company_id": cls.company.id,
                },
                {
                    "name": cls.yesterday - timedelta(days=1),
                    "rate": 0.25,
                    "currency_id": cls.order_currency.id,
                    "company_id": cls.company.id,
                },
            ]
        )
        cls.pricelist = cls.env["product.pricelist"].create(
            {"name": "Order currency pricelist", "currency_id": cls.order_currency.id}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Rate Product", "type": "consu", "list_price": 100.0, "property_account_income_id": income.id}
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Rate Partner",
                "property_account_receivable_id": receivable.id,
                "property_account_payable_id": payable.id,
            }
        )

    def _invoice(self, pricelist=None):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "pricelist_id": (pricelist or self.pricelist).id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 2.0, "price_unit": 100.0})],
            }
        )
        if "journal_id" in order._fields:
            order.journal_id = False
        order.action_confirm()
        invoice = order._create_invoices()
        line = invoice.invoice_line_ids.filtered(lambda l: l.display_type == "product")
        return invoice, line

    def test_rate_filled_and_prices_converted(self):
        invoice, line = self._invoice()
        self.assertEqual(invoice.currency_id, self.company.currency_id)
        self.assertEqual(invoice.sale_source_currency_id, self.order_currency)
        self.assertAlmostEqual(invoice.sale_customer_rate, 5.0)
        self.assertAlmostEqual(line.price_unit, 500.0)

    def test_typed_rate_reprices_the_lines(self):
        invoice, line = self._invoice()
        invoice.sale_customer_rate = 5.1
        invoice._onchange_sale_customer_rate()
        self.assertAlmostEqual(line.price_unit, 510.0)
        self.assertAlmostEqual(invoice.amount_untaxed, 1020.0)

    def test_invoice_date_brings_back_odoo_rate_with_warning(self):
        invoice, line = self._invoice()
        invoice.sale_customer_rate = 5.1
        invoice._onchange_sale_customer_rate()
        invoice.invoice_date = self.yesterday
        result = invoice._onchange_invoice_date()
        self.assertAlmostEqual(invoice.sale_customer_rate, 4.0)
        self.assertAlmostEqual(line.price_unit, 400.0)
        self.assertIn("warning", result)

    def test_invoice_date_without_typed_rate_has_no_warning(self):
        invoice, _line = self._invoice()
        invoice.invoice_date = self.yesterday
        self.assertFalse(invoice._onchange_invoice_date())
        self.assertAlmostEqual(invoice.sale_customer_rate, 4.0)

    def test_same_currency_invoice_has_no_rate(self):
        pricelist = self.env["product.pricelist"].create(
            {"name": "Company currency pricelist", "currency_id": self.company.currency_id.id}
        )
        invoice, line = self._invoice(pricelist)
        self.assertFalse(invoice.sale_source_currency_id)
        self.assertFalse(invoice.sale_customer_rate)
        self.assertAlmostEqual(line.price_unit, 100.0)

    def test_vendor_bill_is_not_repriced(self):
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.partner.id,
                "invoice_line_ids": [(0, 0, {"name": "Service", "quantity": 1, "price_unit": 10.1234})],
            }
        )
        price = bill.invoice_line_ids.price_unit
        bill.invoice_date = self.yesterday
        self.assertIsNone(bill._onchange_invoice_date())
        self.assertEqual(bill.invoice_line_ids.price_unit, price)
        self.assertFalse(bill.sale_source_currency_id)
