# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestCustomRateServer(AccountTestInvoicingCommon):
    """CUSTOMRATE-001: the custom rate is applied on create/write, not only in the onchange."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # official rate: 1 RON = 2 EUR, i.e. 100 EUR = 50 RON
        cls.eur = cls.setup_other_currency("EUR")
        cls.tax = cls.env["account.tax"].create({"name": "TVA 21% test", "amount": 21.0, "type_tax_use": "sale"})

    def _invoice(self, taxes=None):
        return self.init_invoice(
            "out_invoice", amounts=[100.0], currency=self.eur, taxes=taxes or [], invoice_date="2026-10-01"
        )

    def _assert_balances(self, invoice, product, tax, receivable):
        lines = invoice.line_ids
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.display_type == "product").mapped("balance")), product)
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.display_type == "tax").mapped("balance")), tax)
        self.assertAlmostEqual(
            sum(lines.filtered(lambda l: l.display_type == "payment_term").mapped("balance")), receivable
        )
        self.assertAlmostEqual(sum(lines.mapped("debit")), sum(lines.mapped("credit")))

    def test_write_custom_rate_recomputes_balances(self):
        invoice = self._invoice(taxes=self.tax)
        self._assert_balances(invoice, -50.0, -10.5, 60.5)
        # line rates already read in this environment must not stay stale
        self.assertAlmostEqual(invoice.invoice_line_ids.currency_rate, 2.0)

        invoice.write({"currency_rate_custom": 5.0})

        self.assertAlmostEqual(invoice.invoice_currency_rate, 0.2)
        self.assertAlmostEqual(invoice.invoice_line_ids.currency_rate, 0.2)
        # 100 EUR + 21 EUR VAT at 5 RON/EUR, foreign amounts unchanged
        self.assertAlmostEqual(invoice.invoice_line_ids.amount_currency, -100.0)
        self._assert_balances(invoice, -500.0, -105.0, 605.0)
        self.assertAlmostEqual(invoice.amount_total_signed, 605.0)

    def test_create_with_custom_rate(self):
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_date": "2026-10-01",
                "currency_id": self.eur.id,
                "currency_rate_custom": 5.0,
                "invoice_line_ids": [
                    (0, 0, {"product_id": self.product_a.id, "price_unit": 100.0, "tax_ids": [(6, 0, [])]})
                ],
            }
        )
        self._assert_balances(invoice, -500.0, 0.0, 500.0)

    def test_clear_custom_rate_restores_official_rate(self):
        invoice = self._invoice()
        invoice.currency_rate_custom = 5.0
        self._assert_balances(invoice, -500.0, 0.0, 500.0)
        invoice.currency_rate_custom = 0.0
        self.assertAlmostEqual(invoice.invoice_currency_rate, 2.0)
        self._assert_balances(invoice, -50.0, 0.0, 50.0)

    def test_form_edit_same_as_write(self):
        invoice = self._invoice(taxes=self.tax)
        with Form(invoice) as move_form:
            move_form.currency_rate_custom = 5.0
        self._assert_balances(invoice, -500.0, -105.0, 605.0)

    def test_posted_invoice_custom_rate_locked(self):
        invoice = self._invoice()
        invoice.currency_rate_custom = 5.0
        invoice.action_post()
        with self.assertRaises(UserError):
            invoice.write({"currency_rate_custom": 4.0})
        # writing the same value is allowed (e.g. a form save) and changes nothing
        invoice.write({"currency_rate_custom": 5.0})
        self._assert_balances(invoice, -500.0, 0.0, 500.0)

    def test_duplicate_does_not_copy_custom_rate(self):
        invoice = self._invoice()
        invoice.currency_rate_custom = 5.0
        duplicate = invoice.copy()
        self.assertFalse(duplicate.currency_rate_custom)
        self.assertAlmostEqual(duplicate.invoice_currency_rate, 2.0)
        self._assert_balances(duplicate, -50.0, 0.0, 50.0)

    def test_reversal_keeps_custom_rate(self):
        invoice = self._invoice(taxes=self.tax)
        invoice.currency_rate_custom = 5.0
        invoice.action_post()
        reversal = (
            self.env["account.move.reversal"]
            .with_context(active_model="account.move", active_ids=invoice.ids)
            .create({"journal_id": invoice.journal_id.id, "date": invoice.invoice_date})
        )
        credit_note = self.env["account.move"].browse(reversal.refund_moves()["res_id"])
        self.assertEqual(credit_note.move_type, "out_refund")
        self.assertAlmostEqual(credit_note.currency_rate_custom, 5.0)
        self.assertAlmostEqual(credit_note.invoice_currency_rate, 0.2)
        # same RON amounts as the original invoice, with opposite sign
        self._assert_balances(credit_note, 500.0, 105.0, -605.0)

    def test_reverse_moves_direct_keeps_custom_rate(self):
        invoice = self._invoice()
        invoice.currency_rate_custom = 5.0
        invoice.action_post()
        credit_note = invoice._reverse_moves()
        self.assertAlmostEqual(credit_note.currency_rate_custom, 5.0)
        self._assert_balances(credit_note, 500.0, 0.0, -500.0)

    # CUSTOMRATE-002: journal entries do not accept a custom rate

    def _entry_vals(self, **extra):
        vals = {
            "move_type": "entry",
            "date": "2026-10-01",
            "line_ids": [
                (
                    0,
                    0,
                    {
                        "account_id": self.company_data["default_account_revenue"].id,
                        "currency_id": self.eur.id,
                        "amount_currency": -100.0,
                        "balance": -50.0,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "account_id": self.company_data["default_account_expense"].id,
                        "currency_id": self.eur.id,
                        "amount_currency": 100.0,
                        "balance": 50.0,
                    },
                ),
            ],
        }
        vals.update(extra)
        return vals

    def test_entry_rejects_custom_rate_on_create(self):
        with self.assertRaises(ValidationError):
            self.env["account.move"].create(self._entry_vals(currency_rate_custom=5.0))

    def test_entry_rejects_custom_rate_on_write(self):
        entry = self.env["account.move"].create(self._entry_vals())
        with self.assertRaises(ValidationError):
            entry.write({"currency_rate_custom": 5.0})

    def test_entry_keeps_official_rate(self):
        entry = self.env["account.move"].create(self._entry_vals())
        for line in entry.line_ids:
            self.assertAlmostEqual(line.currency_rate, 2.0)
        self.assertEqual(sorted(entry.line_ids.mapped("balance")), [-50.0, 50.0])
        self.assertAlmostEqual(sum(entry.line_ids.mapped("debit")), sum(entry.line_ids.mapped("credit")))

    # CUSTOMRATE-003: the custom rate and the rate in the invoice header cannot diverge

    def _custom_invoice(self):
        invoice = self._invoice(taxes=self.tax)
        invoice.currency_rate_custom = 5.0
        self._assert_balances(invoice, -500.0, -105.0, 605.0)
        return invoice

    def _show_header_rate_in_form(self):
        # The header rate is an invisible field edited by a widget, which Form cannot use
        self.env["ir.ui.view"].create(
            {
                "name": "test.account.move.header.rate",
                "model": "account.move",
                "inherit_id": self.env.ref("account.view_move_form").id,
                "arch": """
                    <field name="invoice_currency_rate" position="attributes">
                        <attribute name="invisible">0</attribute>
                    </field>
                """,
            }
        )

    def test_refresh_official_rate_clears_custom_rate(self):
        invoice = self._custom_invoice()
        invoice.refresh_invoice_currency_rate()
        self.assertFalse(invoice.currency_rate_custom)
        self.assertAlmostEqual(invoice.invoice_currency_rate, 2.0)
        self.assertAlmostEqual(invoice.invoice_line_ids.currency_rate, 2.0)
        self._assert_balances(invoice, -50.0, -10.5, 60.5)

    def test_header_rate_write_clears_custom_rate(self):
        invoice = self._custom_invoice()
        other = self._invoice(taxes=self.tax)
        (invoice | other).write({"invoice_currency_rate": 0.25})
        for move in invoice | other:
            self.assertFalse(move.currency_rate_custom)
            self.assertAlmostEqual(move.invoice_currency_rate, 0.25)
            self.assertAlmostEqual(move.invoice_line_ids.currency_rate, 0.25)
            self._assert_balances(move, -400.0, -84.0, 484.0)

    def test_header_rate_form_clears_custom_rate(self):
        self._show_header_rate_in_form()
        invoice = self._custom_invoice()
        with Form(invoice) as move_form:
            move_form.invoice_currency_rate = 0.25
            self.assertFalse(move_form.currency_rate_custom)
            self.assertAlmostEqual(move_form.invoice_currency_rate, 0.25)
        self.assertFalse(invoice.currency_rate_custom)
        self.assertAlmostEqual(invoice.invoice_currency_rate, 0.25)
        self._assert_balances(invoice, -400.0, -84.0, 484.0)

    def test_form_custom_rate_after_header_rate(self):
        self._show_header_rate_in_form()
        invoice = self._invoice(taxes=self.tax)
        with Form(invoice) as move_form:
            move_form.invoice_currency_rate = 0.25
            move_form.currency_rate_custom = 5.0
            self.assertAlmostEqual(move_form.currency_rate_custom, 5.0)
            self.assertAlmostEqual(move_form.invoice_currency_rate, 0.2)
        self.assertAlmostEqual(invoice.currency_rate_custom, 5.0)
        self._assert_balances(invoice, -500.0, -105.0, 605.0)

    def test_equivalent_header_rate_keeps_custom_rate(self):
        invoice = self._invoice()
        invoice.currency_rate_custom = 4.97
        # the header shows 6 decimals: 1 / 4.97 = 0.201207
        invoice.write({"invoice_currency_rate": 0.201207})
        self.assertAlmostEqual(invoice.currency_rate_custom, 4.97)

    def test_custom_rate_wins_over_header_rate_in_same_values(self):
        invoice = self._invoice(taxes=self.tax)
        invoice.write({"currency_rate_custom": 5.0, "invoice_currency_rate": 0.25})
        self.assertAlmostEqual(invoice.invoice_currency_rate, 0.2)
        self._assert_balances(invoice, -500.0, -105.0, 605.0)
        created = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_date": "2026-10-01",
                "currency_id": self.eur.id,
                "currency_rate_custom": 5.0,
                "invoice_currency_rate": 0.25,
                "invoice_line_ids": [
                    (0, 0, {"product_id": self.product_a.id, "price_unit": 100.0, "tax_ids": [(6, 0, [])]})
                ],
            }
        )
        self.assertAlmostEqual(created.invoice_currency_rate, 0.2)
        self._assert_balances(created, -500.0, 0.0, 500.0)

    def test_posted_header_rate_with_custom_rate_locked(self):
        invoice = self._custom_invoice()
        invoice.action_post()
        with self.assertRaises(UserError):
            invoice.write({"invoice_currency_rate": 0.25})
        self._assert_balances(invoice, -500.0, -105.0, 605.0)
