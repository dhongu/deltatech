# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestExigibilityRate(TransactionCase):
    """Rate at the date the tax becomes due, and down payment regularisation."""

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

    def test_post_on_another_day_converts_again(self):
        invoice, line = self._invoice()
        self.assertAlmostEqual(line.price_unit, 500.0)
        invoice.invoice_date = self.yesterday  # written by code: no onchange
        invoice.action_post()
        self.assertAlmostEqual(line.price_unit, 400.0)
        self.assertAlmostEqual(invoice.sale_customer_rate, 4.0)
        self.assertEqual(invoice.sale_currency_date, self.yesterday)
        self.assertIn("Prices converted again", invoice.message_ids[0].body)

    def test_post_without_date_change_keeps_prices(self):
        invoice, line = self._invoice()
        invoice.action_post()
        self.assertAlmostEqual(line.price_unit, 500.0)
        self.assertEqual(invoice.state, "posted")

    def test_delivery_date_is_the_rate_date(self):
        invoice, line = self._invoice()
        with patch.object(type(invoice), "_sale_delivery_dates", return_value={self.yesterday}):
            self.assertEqual(invoice._get_sale_currency_date(), self.yesterday)
            invoice.action_post()
        self.assertAlmostEqual(invoice.sale_customer_rate, 4.0)
        self.assertAlmostEqual(line.price_unit, 400.0)

    def test_delivery_after_invoice_date_keeps_invoice_date(self):
        invoice, _line = self._invoice()
        invoice.invoice_date = self.yesterday
        with patch.object(type(invoice), "_sale_delivery_dates", return_value={self.today}):
            self.assertEqual(invoice._get_sale_currency_date(), self.yesterday)

    def test_deliveries_on_different_days_keep_invoice_date_and_warn(self):
        invoice, line = self._invoice()
        with patch.object(type(invoice), "_sale_delivery_dates", return_value={self.today, self.yesterday}):
            self.assertEqual(invoice._get_sale_currency_date(), self.today)
            invoice.action_post()
        self.assertAlmostEqual(line.price_unit, 500.0)
        self.assertIn("different days", "".join(invoice.message_ids.mapped("body")))

    def _deliver_yesterday(self, order, qty):
        picking = order.picking_ids
        picking.move_ids.quantity = qty
        picking.with_context(skip_backorder=True).button_validate()
        picking.move_ids.date = fields.Datetime.now() - timedelta(days=1)

    def test_partial_delivery_warns_about_the_quantity_not_delivered(self):
        if "move_ids" not in self.env["sale.order.line"]._fields:
            self.skipTest("sale_stock is not installed")
        order = self._order(qty=10.0)
        self._deliver_yesterday(order, 4.0)
        invoice = order._create_invoices()
        invoice.action_post()
        self.assertEqual(invoice.sale_currency_date, self.yesterday)
        self.assertIn("more than was delivered", "".join(invoice.message_ids.mapped("body")))

    def test_invoice_of_the_delivered_quantity_does_not_warn(self):
        if "move_ids" not in self.env["sale.order.line"]._fields:
            self.skipTest("sale_stock is not installed")
        order = self._order(qty=10.0)
        self._deliver_yesterday(order, 4.0)
        invoice = order._create_invoices()
        invoice.invoice_line_ids.filtered("product_id").quantity = 4.0
        invoice.action_post()
        self.assertNotIn("more than was delivered", "".join(invoice.message_ids.mapped("body")))

    def test_missing_rate_refuses_posting(self):
        invoice, line = self._invoice()
        invoice.invoice_date = self.today - timedelta(days=60)
        with self.assertRaises(UserError):
            invoice.action_post()
        self.assertEqual(invoice.state, "draft")
        self.assertAlmostEqual(line.price_unit, 500.0)

    def test_old_rate_refuses_posting(self):
        invoice, _line = self._invoice()
        invoice.invoice_date = self.today + timedelta(days=30)
        with self.assertRaises(UserError):
            invoice.action_post()

    def test_typed_rate_is_kept_at_posting(self):
        invoice, line = self._invoice()
        invoice.sale_customer_rate = 5.1
        invoice._onchange_sale_customer_rate()
        invoice.invoice_date = self.yesterday
        invoice.action_post()
        self.assertAlmostEqual(invoice.sale_customer_rate, 5.1)
        self.assertAlmostEqual(line.price_unit, 510.0)

    def test_manual_price_is_kept_at_posting(self):
        invoice, line = self._invoice()
        line.price_unit = 480.0
        invoice.invoice_date = self.yesterday
        invoice.action_post()
        self.assertAlmostEqual(line.price_unit, 480.0)
        self.assertIn("typed by hand", invoice.message_ids[0].body)

    def test_reprice_button_follows_the_date(self):
        invoice, line = self._invoice()
        invoice.invoice_date = self.yesterday
        self.assertTrue(invoice.sale_currency_stale)
        invoice.action_sale_currency_reprice()
        self.assertFalse(invoice.sale_currency_stale)
        self.assertAlmostEqual(line.price_unit, 400.0)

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

    def test_down_payment_is_kept_in_the_advance_currency_amount(self):
        order = self._order()  # 2 x 100 = 200 in the order currency
        advance = self._advance(order, 100.0)  # today, rate 5.0: 500
        self.assertAlmostEqual(advance.amount_untaxed, 500.0)
        final = self._final(order, self.yesterday)  # the rate drops to 4.0
        final.action_post()
        down_payment = final.invoice_line_ids.filtered(lambda l: l.is_downpayment and l.quantity < 0)
        self.assertAlmostEqual(down_payment.price_unit * down_payment.quantity, -500.0)
        adjustment = final.invoice_line_ids.filtered("sale_currency_adjustment")
        # 100 x (5.0 - 4.0)
        self.assertAlmostEqual(adjustment.price_unit, 100.0)
        # base = 100 x 5.0 (down payment) + 100 x 4.0 (rest) = 900; the down payment reversal brings 400 to pay
        self.assertAlmostEqual(final.amount_untaxed, 400.0)

    def test_down_payment_with_rate_up(self):
        order = self._order()
        self.env["res.currency.rate"].search(
            [("currency_id", "=", self.order_currency.id), ("name", "=", self.rate_day_today)]
        ).rate = 0.25  # today 4.0, yesterday 4.0 -> make yesterday 5.0
        self.env["res.currency.rate"].search(
            [("currency_id", "=", self.order_currency.id), ("name", "=", self.rate_day_yesterday)]
        ).rate = 0.2
        advance = self._advance(order, 100.0)  # yesterday-style rate: advance today at 4.0 = 400
        self.assertAlmostEqual(advance.amount_untaxed, 400.0)
        final = self._final(order, self.yesterday)  # rate 5.0
        final.action_post()
        adjustment = final.invoice_line_ids.filtered("sale_currency_adjustment")
        self.assertAlmostEqual(adjustment.price_unit, -100.0)  # 100 x (4.0 - 5.0)
        self.assertAlmostEqual(final.amount_untaxed, 500.0)  # 100 EUR rest x 5.0

    def test_down_payment_without_rate_change_has_no_adjustment(self):
        order = self._order()
        self._advance(order, 100.0)
        final = self._final(order, self.today)
        final.action_post()
        self.assertFalse(final.invoice_line_ids.filtered("sale_currency_adjustment"))
        self.assertAlmostEqual(final.amount_untaxed, 500.0)

    def test_draft_without_date_is_converted_at_posting_day(self):
        """A draft created on an earlier day, with no invoice date, is dated today at posting."""
        invoice, line = self._invoice()
        # as if the draft had been converted yesterday, at the rate of yesterday
        invoice.write({"invoice_date": False, "date": self.yesterday, "sale_currency_date": self.yesterday})
        invoice.sale_customer_rate = invoice.sale_odoo_rate = 4.0
        line.price_unit = 400.0
        invoice.action_post()
        self.assertEqual(invoice.invoice_date, self.today)
        self.assertAlmostEqual(invoice.sale_customer_rate, 5.0)
        self.assertAlmostEqual(line.price_unit, 500.0)

    def test_credit_note_keeps_the_invoice_prices(self):
        invoice, line = self._invoice()
        invoice.action_post()
        credit = invoice._reverse_moves([{"invoice_date": self.yesterday, "date": self.yesterday}])
        self.assertAlmostEqual(credit.invoice_line_ids.filtered("price_unit").price_unit, line.price_unit)
        credit.action_post()
        self.assertAlmostEqual(credit.amount_untaxed, invoice.amount_untaxed)

    def test_credit_note_date_change_keeps_the_prices(self):
        invoice, line = self._invoice()
        invoice.action_post()
        credit = invoice._reverse_moves([{"invoice_date": self.today, "date": self.today}])
        self.assertFalse(credit.sale_source_currency_id)
        credit.invoice_date = self.yesterday
        self.assertIsNone(credit._onchange_invoice_date())
        self.assertAlmostEqual(credit.invoice_line_ids.filtered("price_unit").price_unit, line.price_unit)

    def test_rate_age_counts_from_the_first_day_it_applies(self):
        """A rate dated D applies from D+1; it is accepted for 4 more days, then the posting is refused."""
        invoice, _line = self._invoice()
        first_day = self.rate_day_today + timedelta(days=1)
        invoice._sale_currency_check_rates(first_day + timedelta(days=4))
        with self.assertRaises(UserError):
            invoice._sale_currency_check_rates(first_day + timedelta(days=5))

    def test_first_rate_does_not_apply_on_its_own_date(self):
        """Without an earlier rate, Odoo falls back on a later one: the posting is refused."""
        invoice, _line = self._invoice()
        invoice._sale_currency_check_rates(self.rate_day_yesterday + timedelta(days=1))
        with self.assertRaises(UserError):
            invoice._sale_currency_check_rates(self.rate_day_yesterday)

    def test_down_payment_account_is_closed_by_the_final_invoice(self):
        """The down payment account (419) ends at zero; the income is the base of point 35 para. (2)."""
        account = self.env["account.account"].create(
            {"name": "Advances received", "code": "X419EXIG", "account_type": "liability_current"}
        )
        self.company.downpayment_account_id = account
        order = self._order()  # 2 x 100 = 200 in the order currency
        advance = self._advance(order, 100.0)  # rate 5.0
        final = self._final(order, self.yesterday)  # rate 4.0
        final.action_post()
        lines = (advance | final).line_ids
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.account_id == account).mapped("balance")), 0.0)
        income = lines.filtered(lambda l: l.display_type == "product" and l.account_id != account)
        # 100 x 5.0 (covered by the down payment) + 100 x 4.0 (rest)
        self.assertAlmostEqual(sum(income.mapped("balance")), -900.0)

    def test_draft_down_payment_is_deducted(self):
        """A down payment invoice still in draft is deducted, as in standard Odoo."""
        order = self._order()
        self.env["sale.advance.payment.inv"].with_context(active_model="sale.order", active_ids=order.ids).create(
            {"advance_payment_method": "fixed", "fixed_amount": 100.0}
        ).create_invoices()
        advance = order.invoice_ids
        self.assertEqual(advance.state, "draft")
        final = order._create_invoices(final=True)
        reversal = final.invoice_line_ids.filtered(lambda l: l.is_downpayment and l.quantity < 0)
        self.assertAlmostEqual(reversal.price_unit, 500.0)

    def test_delivery_dates_from_the_stock_moves(self):
        if "move_ids" not in self.env["sale.order.line"]._fields:
            self.skipTest("sale_stock is not installed")
        order = self._order()
        picking = order.picking_ids
        picking.move_ids.quantity = 2.0
        picking.button_validate()
        picking.move_ids.date = fields.Datetime.now() - timedelta(days=1)
        invoice = order._create_invoices()
        self.assertEqual(invoice._sale_delivery_dates(), {self.yesterday})
        invoice.action_post()
        self.assertAlmostEqual(invoice.invoice_line_ids.filtered("product_id").price_unit, 400.0)

    def test_partial_deduction_adjusts_only_the_deducted_part(self):
        """Half of the down payment deducted on each of two invoices: each half is adjusted once."""
        order = self._order(qty=4.0)  # 4 x 100 = 400 in the order currency
        self._advance(order, 100.0)  # rate 5.0: 500
        adjustments = []
        for _step in range(2):
            final = self._final(order, self.yesterday)  # rate 4.0
            reversal = final.invoice_line_ids.filtered(lambda l: l.is_downpayment and l.quantity < 0)
            self.assertTrue(reversal)
            reversal.price_unit = 250.0
            final.invoice_line_ids.filtered(lambda l: l.product_id).quantity = 2.0
            final.action_post()
            adjustments += final.invoice_line_ids.filtered("sale_currency_adjustment").mapped("price_unit")
        self.assertEqual(len(adjustments), 2)
        for adjustment in adjustments:
            self.assertAlmostEqual(adjustment, 50.0)  # 50 x (5.0 - 4.0)

    def test_draft_without_rate_date_takes_the_down_payment_amount(self):
        """A final invoice drafted before the update: its down payment line had been converted again."""
        order = self._order()
        self._advance(order, 100.0)  # rate 5.0: 500
        final = self._final(order, self.yesterday)  # rate 4.0
        reversal = final.invoice_line_ids.filtered(lambda l: l.is_downpayment and l.quantity < 0)
        reversal.price_unit = 400.0
        final.invoice_line_ids.filtered("sale_currency_adjustment").unlink()
        final.write({"sale_currency_date": False, "sale_customer_rate": 0.0, "sale_odoo_rate": 0.0})
        final.action_post()
        self.assertAlmostEqual(reversal.price_unit, 500.0)
        self.assertAlmostEqual(final.amount_untaxed, 400.0)
