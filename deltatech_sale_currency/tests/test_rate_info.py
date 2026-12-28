# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from lxml import html

from odoo.tests import Form, tagged
from odoo.tools import format_date

from .common import SaleCurrencyCommon


@tagged("post_install", "-at_install")
class TestRateInfo(SaleCurrencyCommon):
    """Rate and totals in the order currency, on the invoice and on its PDF."""

    def _report_text(self, invoice):
        content = self.env["ir.actions.report"]._render_qweb_html("account.account_invoices", invoice.ids)[0]
        return " ".join(html.fromstring(content).text_content().split())

    def test_totals_in_the_order_currency(self):
        self.product.taxes_id = self.env["account.tax"].create(
            {"name": "VAT 21", "amount": 21.0, "type_tax_use": "sale", "company_id": self.company.id}
        )
        invoice, line = self._invoice()  # 2 x 100 at 5.0
        self.assertAlmostEqual(invoice.amount_total, 1210.0)
        self.assertAlmostEqual(invoice.sale_source_amount_untaxed, 200.0)
        self.assertAlmostEqual(invoice.sale_source_amount_tax, 42.0)
        self.assertAlmostEqual(invoice.sale_source_amount_total, 242.0)
        self.assertAlmostEqual(line.sale_source_price_unit, 100.0)

    def test_totals_follow_the_typed_rate(self):
        invoice, line = self._invoice()
        invoice.sale_customer_rate = 5.1
        invoice._onchange_sale_customer_rate()
        self.assertAlmostEqual(invoice.sale_source_amount_total, 200.0)
        self.assertAlmostEqual(line.sale_source_price_unit, 100.0)

    def test_totals_are_kept_after_the_currency_rate_changes(self):
        invoice, _line = self._invoice()
        invoice.action_post()
        self.order_currency.rate_ids.filtered(lambda r: r.name == self.rate_day_today).rate = 0.1
        invoice.invalidate_recordset()
        self.assertAlmostEqual(invoice.sale_customer_rate, 5.0)
        self.assertAlmostEqual(invoice.sale_source_amount_total, 200.0)

    def test_final_invoice_shows_the_rest_in_the_order_currency(self):
        order = self._order()
        self._advance(order, 100.0)  # at 5.0
        final = self._final(order, self.yesterday)  # at 4.0, with a base adjustment
        final.action_post()
        self.assertAlmostEqual(final.sale_source_amount_total, 100.0)
        lines = final.invoice_line_ids.filtered(lambda l: l.display_type == "product")
        reversal = lines.filtered(lambda l: l.is_downpayment and l.quantity < 0)
        adjustment = lines.filtered("sale_currency_adjustment")
        self.assertTrue(reversal and adjustment)
        self.assertFalse(any((reversal | adjustment).mapped("sale_source_price_unit")))
        self.assertAlmostEqual((lines - reversal - adjustment).sale_source_price_unit, 100.0)

    def test_same_currency_has_no_information(self):
        self.pricelist.currency_id = self.company.currency_id
        self.company.sale_currency_print_rate = self.company.sale_currency_print_totals = True
        invoice, line = self._invoice()
        self.assertFalse(invoice.sale_source_amount_total)
        self.assertFalse(line.sale_source_price_unit)
        self.assertFalse(invoice._get_sale_currency_rate_text())
        self.assertNotIn("Exchange rate:", self._report_text(invoice))

    def test_rate_text_has_the_date_only_for_the_odoo_rate(self):
        invoice, _line = self._invoice()
        expected = f"1 {self.order_currency.name} = 5.0000 {self.company.currency_id.name}"
        self.assertEqual(invoice._get_sale_currency_rate_text(), f"{expected} ({format_date(self.env, self.today)})")
        invoice.sale_customer_rate = 5.1
        self.assertEqual(invoice._get_sale_currency_rate_text(), expected.replace("5.0000", "5.1000"))

    def test_report_options(self):
        invoice, _line = self._invoice()
        invoice.action_post()
        rate = invoice._get_sale_currency_rate_text()
        total = f"Total in {self.order_currency.name}:"

        text = self._report_text(invoice)
        self.assertNotIn(rate, text)
        self.assertNotIn(total, text)

        self.company.sale_currency_print_rate = True
        text = self._report_text(invoice)
        self.assertIn(rate, text)
        self.assertNotIn(total, text)

        self.company.write({"sale_currency_print_rate": False, "sale_currency_print_totals": True})
        text = self._report_text(invoice)
        self.assertNotIn(rate, text)
        self.assertIn(total, text)
        self.assertIn("200.00", text)

    def test_settings_are_saved_on_the_company(self):
        with Form(self.env["res.config.settings"]) as settings:
            settings.sale_currency_print_rate = True
            settings.sale_currency_print_totals = True
        settings.record.execute()
        self.assertTrue(self.company.sale_currency_print_rate)
        self.assertTrue(self.company.sale_currency_print_totals)

    def test_invoice_form_opens(self):
        invoice, _line = self._invoice()
        with Form(invoice) as form:
            self.assertAlmostEqual(form.sale_source_amount_total, 200.0)
