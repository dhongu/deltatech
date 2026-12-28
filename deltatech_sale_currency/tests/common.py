# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase


class SaleCurrencyCommon(TransactionCase):
    """Order in another currency; the rate is 5.0 today and 4.0 yesterday."""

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
        income = cls._get_account("income", "XSALEEXIG")
        receivable = cls._get_account("asset_receivable", "XRECEXIG", reconcile=True)
        payable = cls._get_account("liability_payable", "XPAYEXIG", reconcile=True)
        # the order currency: any currency other than the company one
        eur = cls.env.ref("base.EUR")
        cls.order_currency = eur if eur != cls.company.currency_id else cls.env.ref("base.USD")
        cls.order_currency.active = True
        cls.today = fields.Date.context_today(cls.env.user)
        cls.yesterday = cls.today - timedelta(days=1)
        # Odoo 20: a rate applies from the day after its date
        cls.rate_day_today = cls.today - timedelta(days=1)
        cls.rate_day_yesterday = cls.yesterday - timedelta(days=1)
        cls.order_currency.rate_ids.filtered(lambda r: r.company_id in (cls.company, cls.env["res.company"])).unlink()
        # rate = order currency units for 1 company currency unit: 0.2 means 5.0 for 1, 0.25 means 4.0 for 1
        cls.env["res.currency.rate"].create(
            [
                {
                    "name": cls.rate_day_today,
                    "rate": 0.2,
                    "currency_id": cls.order_currency.id,
                    "company_id": cls.company.id,
                },
                {
                    "name": cls.rate_day_yesterday,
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
            {
                "name": "Rate Product",
                "type": "consu",
                "list_price": 100.0,
                "property_account_income_id": income.id,
                "taxes_id": [(5, 0, 0)],
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Rate Partner",
                "property_account_receivable_id": receivable.id,
                "property_account_payable_id": payable.id,
            }
        )

    def _order(self, qty=2.0):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "pricelist_id": self.pricelist.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": qty, "price_unit": 100.0})],
            }
        )
        if "journal_id" in order._fields:
            order.journal_id = False
        order.action_confirm()
        return order

    def _invoice(self):
        invoice = self._order()._create_invoices()
        return invoice, invoice.invoice_line_ids.filtered(lambda l: l.display_type == "product")

    def _advance(self, order, amount, method="fixed"):
        wizard = (
            self.env["sale.advance.payment.inv"]
            .with_context(active_model="sale.order", active_ids=order.ids)
            .create({"advance_payment_method": method, "fixed_amount": amount, "amount": amount})
        )
        wizard.create_invoices()
        advance = order.invoice_ids
        advance.action_post()
        return advance

    def _final(self, order, final_date):
        wizard = (
            self.env["sale.advance.payment.inv"]
            .with_context(active_model="sale.order", active_ids=order.ids)
            .create({"advance_payment_method": "delivered"})
        )
        wizard.create_invoices()
        final = (order.invoice_ids - order.invoice_ids.filtered(lambda m: m.state == "posted"))[:1]
        final.invoice_date = final_date
        return final
