# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import io
from datetime import date

import openpyxl

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools.binary import BinaryBytes

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestImportLinesAccount(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.company_data["company"]
        Account = cls.env["account.account"]

        def account(code, account_type, name=None, reconcile=False):
            return Account.create(
                {"code": code, "name": name or code, "account_type": account_type, "reconcile": reconcile}
            )

        cls.acc_expense = account("964100", "expense", "Salaries")
        cls.acc_payroll = account("942100", "liability_current", "Employees")
        cls.acc_bank = account("951210", "asset_cash", "Bank")
        cls.acc_capital = account("910120", "equity", "Capital")
        cls.acc_891 = account("989100", "equity", "Opening balance")
        cls.acc_receivable = account("941110", "asset_receivable", "Customers", reconcile=True)
        cls.acc_vat_in = account("944260", "asset_current", "VAT deductible")
        cls.acc_supplier = account("940100", "liability_payable", "Suppliers", reconcile=True)
        cls.acc_revenue = account("970400", "income", "Services")
        cls.misc = cls.company_data["default_journal_misc"]

        Tag = cls.env["account.account.tag"]
        country = company.account_fiscal_country_id or cls.env.ref("base.ro")
        cls.tag_base = Tag.create({"name": "+24_base", "applicability": "taxes", "country_id": country.id})
        cls.tag_vat = Tag.create({"name": "+24_vat", "applicability": "taxes", "country_id": country.id})
        cls.tag_base_refund = Tag.create({"name": "-24_base", "applicability": "taxes", "country_id": country.id})
        cls.tag_vat_refund = Tag.create({"name": "-24_vat", "applicability": "taxes", "country_id": country.id})
        cls.tax_purchase = cls.env["account.tax"].create(
            {
                "name": "TVA deductibil 21% import",
                "invoice_label": "TVA21D",
                "type_tax_use": "purchase",
                "amount": 21.0,
                "country_id": country.id,
                "invoice_repartition_line_ids": [
                    Command.create({"repartition_type": "base", "tag_ids": [Command.set(cls.tag_base.ids)]}),
                    Command.create(
                        {
                            "repartition_type": "tax",
                            "account_id": cls.acc_vat_in.id,
                            "tag_ids": [Command.set(cls.tag_vat.ids)],
                        }
                    ),
                ],
                "refund_repartition_line_ids": [
                    Command.create({"repartition_type": "base", "tag_ids": [Command.set(cls.tag_base_refund.ids)]}),
                    Command.create(
                        {
                            "repartition_type": "tax",
                            "account_id": cls.acc_vat_in.id,
                            "tag_ids": [Command.set(cls.tag_vat_refund.ids)],
                        }
                    ),
                ],
            }
        )
        cls.tax_sale = cls.company_data["default_tax_sale"]
        cls.partner = cls.env["res.partner"].create({"name": "Import Partner SRL", "vat": "RO1234567"})
        cls.analytic_plan = cls.env["account.analytic.plan"].create({"name": "Import plan"})
        cls.analytic_admin = cls.env["account.analytic.account"].create(
            {"name": "Administration", "code": "ADMIN", "plan_id": cls.analytic_plan.id}
        )
        cls.analytic_sales = cls.env["account.analytic.account"].create(
            {"name": "Sales", "code": "SALES", "plan_id": cls.analytic_plan.id}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Import Service", "default_code": "IMP-SRV", "type": "service", "list_price": 100}
        )

    # ------------------------------------------------------------------
    @classmethod
    def _file(cls, rows, file_type="xlsx"):
        if file_type == "xlsx":
            book = openpyxl.Workbook()
            for row in rows:
                book.active.append(row)
            buffer = io.BytesIO()
            book.save(buffer)
            return BinaryBytes(buffer.getvalue())
        return BinaryBytes("\n".join(";".join(str(v) for v in row) for row in rows).encode())

    def _wizard(self, import_type, rows, file_type="xlsx", **vals):
        values = {
            "import_type": import_type,
            "file": self._file(rows, file_type),
            "file_name": f"import.{file_type}",
            "journal_id": self.misc.id,
        }
        values.update(vals)
        wizard = self.env["import.lines.account.wizard"].create(values)
        wizard.action_load()
        return wizard

    def _import(self, wizard):
        wizard.action_preview()
        action = wizard.action_import()
        return self.env["account.move"].search(action["domain"], order="id")

    # ------------------------------------------------------------------
    def test_entries_grouped_and_attached(self):
        """CA1, CA11: rows grouped into entries by number/date/journal; preview writes nothing."""
        rows = [
            ["Number", "Date", "Journal", "Account", "Label", "Debit", "Credit"],
            ["NC-1", "2026-01-31", self.misc.code, "964100", "Salaries", 1000, None],
            ["NC-1", "2026-01-31", self.misc.code, "942100", "Salaries", None, 1000],
            ["NC-2", "2026-01-31", self.misc.code, "964100", "Bonus", 250.5, None],
            ["NC-2", "2026-01-31", self.misc.code, "942100", "Bonus", None, 250.5],
            [None, None, None, None, "Total", 1250.5, 1250.5],
        ]
        wizard = self._wizard("entry", rows)
        self.assertEqual(
            wizard.column_ids.mapped("target"), ["ref", "date", "journal", "account", "label", "debit", "credit"]
        )
        moves_before = self.env["account.move"].search_count([])
        wizard.action_preview()
        self.assertEqual((wizard.document_count, wizard.ok_count, wizard.error_count), (2, 4, 0))
        self.assertEqual(self.env["account.move"].search_count([]), moves_before, "CA11: preview writes nothing")
        moves = self._import(wizard)
        self.assertEqual(moves.mapped("ref"), ["NC-1", "NC-2"])
        self.assertEqual(moves.mapped("state"), ["posted", "posted"])
        self.assertEqual(moves[1].amount_total, 250.5)
        self.assertRecordValues(
            moves[0].line_ids.sorted("balance"),
            [
                {"account_id": self.acc_payroll.id, "balance": -1000.0, "name": "Salaries"},
                {"account_id": self.acc_expense.id, "balance": 1000.0, "name": "Salaries"},
            ],
        )
        attachments = self.env["ir.attachment"].search(
            [("res_model", "=", "account.move"), ("res_id", "in", moves.ids)]
        )
        self.assertEqual(len(attachments), 2)
        self.assertEqual(set(attachments.mapped("name")), {"import.xlsx"})

    def test_unbalanced_entry_refused(self):
        """CA2, CA4: an unbalanced entry is refused as a whole, the error names row and column."""
        rows = [
            ["Number", "Date", "Account", "Debit", "Credit"],
            ["NC-1", "2026-01-31", "964100", 100, None],
            ["NC-1", "2026-01-31", "942100", None, 90],
            ["NC-2", "2026-01-31", "964100", 50, None],
            ["NC-2", "2026-01-31", "XXX", None, 50],
            ["NC-3", "2026-01-31", "964100", 10, None],
            ["NC-3", "2026-01-31", "942100", None, 10],
        ]
        wizard = self._wizard("entry", rows)
        wizard.action_preview()
        errors = wizard.row_ids.filtered(lambda r: r.status == "error")
        self.assertEqual(errors.mapped("row_number"), [2, 3, 5])
        self.assertIn("not balanced", errors[0].message)
        self.assertIn("10.0", errors[0].message)
        self.assertEqual(wizard.row_ids.filtered(lambda r: r.row_number == 4).status, "document")
        self.assertEqual(wizard.row_ids.filtered(lambda r: r.row_number == 5).column, "Account")
        with self.assertRaises(UserError) as caught:
            wizard.action_import()
        self.assertIn("Row 5, column Account: account XXX not found", str(caught.exception))
        wizard.skip_errors = True
        moves = self._import(wizard)
        self.assertEqual(moves.mapped("ref"), ["NC-3"], "CA2: the unbalanced entry is never created")

    def test_lock_date_refused(self):
        """CA3: a row in a locked period is an error on the Date column."""
        self.company_data["company"].fiscalyear_lock_date = date(2025, 12, 31)
        rows = [
            ["Number", "Date", "Account", "Debit", "Credit"],
            ["NC-1", "2025-12-15", "964100", 100, None],
            ["NC-1", "2025-12-15", "942100", None, 100],
        ]
        wizard = self._wizard("entry", rows)
        wizard.action_preview()
        self.assertEqual(wizard.row_ids.mapped("status"), ["error", "error"])
        self.assertEqual(wizard.row_ids[0].column, "Date")
        self.assertIn("locked period", wizard.row_ids[0].message)
        with self.assertRaises(UserError):
            wizard.action_import()

    def test_vat_lines_with_grids(self):
        """CA5: base line and VAT line get the tax, the distribution line and the grid tags; amounts kept."""
        rows = [
            ["Number", "Date", "Account", "Partner", "Debit", "Credit", "Taxes"],
            ["NA-1", "2026-02-10", "964100", "RO1234567", 1000, None, "TVA deductibil 21% import"],
            ["NA-1", "2026-02-10", "944260", "RO1234567", 210.01, None, "TVA21D"],
            ["NA-1", "2026-02-10", "940100", "RO1234567", None, 1210.01, None],
        ]
        move = self._import(self._wizard("entry", rows))
        self.assertEqual(move.state, "posted")
        base = move.line_ids.filtered(lambda line: line.account_id == self.acc_expense)
        vat = move.line_ids.filtered(lambda line: line.account_id == self.acc_vat_in)
        self.assertEqual(len(move.line_ids), 3, "no tax line is added or recomputed")
        self.assertRecordValues(
            base, [{"tax_ids": self.tax_purchase.ids, "tax_tag_ids": self.tag_base.ids, "balance": 1000.0}]
        )
        self.assertRecordValues(
            vat,
            [
                {
                    "tax_line_id": self.tax_purchase.id,
                    "tax_tag_ids": self.tag_vat.ids,
                    "balance": 210.01,
                    "tax_base_amount": 1000.0,
                    "partner_id": self.partner.id,
                }
            ],
        )
        self.assertEqual(vat.tax_repartition_line_id.document_type, "invoice")

    def test_analytic_currency_due_date(self):
        """CA6: analytic distribution, partner, currency with amount in currency and due date."""
        eur = self.env.ref("base.EUR")
        usd = self.env.ref("base.USD")
        foreign = eur if self.company_data["currency"] != eur else usd
        foreign.active = True
        rows = [
            ["Number", "Date", "Account", "Partner", "Debit", "Credit", "Currency", "Amount in Currency"]
            + ["Due Date", "Analytic"],
            ["NC-9", "2026-03-01", "964100", None, 500, None, None, None, None, "ADMIN:60;SALES:40"],
            ["NC-9", "2026-03-01", "940100", "Import Partner SRL", None, 500, foreign.name, 100, "2026-03-31", None],
        ]
        move = self._import(self._wizard("entry", rows))
        expense = move.line_ids.filtered(lambda line: line.account_id == self.acc_expense)
        supplier = move.line_ids.filtered(lambda line: line.account_id == self.acc_supplier)
        self.assertEqual(
            expense.analytic_distribution,
            {str(self.analytic_admin.id): 60.0, str(self.analytic_sales.id): 40.0},
        )
        self.assertRecordValues(
            supplier,
            [
                {
                    "partner_id": self.partner.id,
                    "currency_id": foreign.id,
                    "amount_currency": -100.0,
                    "balance": -500.0,
                    "date_maturity": date(2026, 3, 31),
                }
            ],
        )

    def test_invoices_all_types(self):
        """CA7: customer invoice, vendor bill and both credit notes, header and lines on the same rows."""
        rows = [
            ["Number", "Document Type", "Invoice Date", "Partner", "Product", "Label", "Account", "Quantity"]
            + ["Unit Price", "Taxes", "Due Date"],
            ["F-1", "out_invoice", "2026-04-01", "RO1234567", "IMP-SRV", None, None, 2, 100, None, "2026-05-01"],
            ["F-1", "out_invoice", "2026-04-01", "RO1234567", None, "Transport", "970400", 1, 50, None, None],
            ["B-7", "Vendor Bill", "2026-04-02", "RO1234567", None, "Office", "964100", 1, 1000, "TVA21D", None],
            ["NC-C", "credit note", "2026-04-03", "RO1234567", "IMP-SRV", None, None, 1, 100, None, None],
            ["NC-F", "in_refund", "2026-04-04", "RO1234567", None, "Return", "964100", 1, 200, "TVA21D", None],
        ]
        moves = self._import(self._wizard("invoice", rows, journal_id=False))
        self.assertEqual(moves.mapped("move_type"), ["out_invoice", "in_invoice", "out_refund", "in_refund"])
        self.assertEqual(moves.mapped("ref"), ["F-1", "B-7", "NC-C", "NC-F"])
        self.assertEqual(moves.mapped("state"), ["posted"] * 4)
        invoice, bill, __, refund = moves
        self.assertEqual(invoice.amount_untaxed, 250.0)
        self.assertEqual(invoice.invoice_line_ids[0].product_id, self.product)
        self.assertFalse(invoice.invoice_line_ids.tax_ids, "the Taxes column is mapped and empty: no tax")
        self.assertEqual(invoice.invoice_date_due, date(2026, 5, 1))
        self.assertEqual(bill.amount_total, 1210.0)
        self.assertEqual(bill.invoice_line_ids.account_id, self.acc_expense)
        self.assertEqual(refund.amount_tax, 42.0)

    def test_invoice_with_payment(self):
        """CA8: the payment of the file is registered on the posted invoice."""
        bank = self.company_data["default_journal_bank"]
        rows = [
            ["Number", "Invoice Date", "Partner", "Account", "Unit Price", "Payment Amount", "Payment Date"],
            ["F-20", "2026-05-01", "RO1234567", "970400", 1000, 400, "2026-05-10"],
            ["F-21", "2026-05-01", "RO1234567", "970400", 300, 300, "2026-05-10"],
        ]
        moves = self._import(self._wizard("invoice", rows, journal_id=False, payment_journal_id=bank.id))
        self.assertEqual(moves.mapped("amount_residual"), [600.0, 0.0])
        self.assertIn(moves[0].payment_state, ("partial", "in_payment"))
        self.assertIn(moves[1].payment_state, ("paid", "in_payment"))

    def test_opening_balance(self):
        """CA9: opening balance entry; the difference goes to the counterpart account, else refused."""
        rows = [
            ["Account", "Partner", "Label", "Sold final debitor", "Sold final creditor", "Due Date"],
            ["951210", None, "Bank", 15000, None, None],
            ["941110", "RO1234567", "Invoice F-0950", 2380, None, "2026-01-15"],
            ["910120", None, "Capital", None, 10000, None],
        ]
        wizard = self._wizard("opening", rows, date=date(2025, 12, 31))
        self.assertEqual(wizard.column_ids.mapped("target")[3:5], ["debit", "credit"])
        wizard.action_preview()
        self.assertEqual(wizard.error_count, 3)
        self.assertIn("set a counterpart account", wizard.row_ids[0].message)

        wizard.write({"counterpart_account_id": self.acc_891.id, "state": "map"})
        move = self._import(wizard)
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.date, date(2025, 12, 31))
        self.assertEqual(move.ref, "Opening balance")
        counterpart = move.line_ids.filtered(lambda line: line.account_id == self.acc_891)
        self.assertEqual(counterpart.balance, -7380.0)
        receivable = move.line_ids.filtered(lambda line: line.account_id == self.acc_receivable)
        self.assertRecordValues(
            receivable, [{"partner_id": self.partner.id, "balance": 2380.0, "date_maturity": date(2026, 1, 15)}]
        )

    def test_opening_balance_partner_required(self):
        """CA9: a receivable or payable balance needs the partner."""
        rows = [["Account", "Debit", "Credit"], ["941110", 100, None], ["910120", None, 100]]
        wizard = self._wizard("opening", rows, date=date(2025, 12, 31))
        wizard.action_preview()
        self.assertEqual(wizard.row_ids[0].status, "error")
        self.assertEqual(wizard.row_ids[0].column, "Partner")

    def test_templates_recognised(self):
        """CA10: the template of each type is recognised without manual mapping."""
        for import_type in ("entry", "invoice", "opening"):
            wizard = self.env["import.lines.account.wizard"].create({"import_type": import_type})
            action = wizard.action_download_template()
            attachment = self.env["ir.attachment"].browse(int(action["url"].split("/")[3].split("?")[0]))
            wizard.write({"file": attachment.raw, "file_name": attachment.name})
            wizard.action_load()
            self.assertTrue(all(wizard.column_ids.mapped("target")), import_type)

    def test_saved_mapping(self):
        """Saved mapping: the columns of a file without titles are mapped again by position."""
        rows = [["NC-1", "964100", 10, None], ["NC-1", "942100", None, 10]]
        wizard = self._wizard("entry", rows, has_header=False, date=date(2026, 1, 31))
        targets = {1: "ref", 2: "account", 3: "debit", 4: "credit"}
        for column in wizard.column_ids:
            column.target = targets[column.column_index]
        wizard.mapping_name = "Payroll"
        wizard.action_save_mapping()
        mapping = wizard.mapping_id
        self.assertEqual(mapping.res_model, "import.account.entry")
        wizard2 = self._wizard("entry", rows, has_header=False, mapping_id=mapping.id, date=date(2026, 1, 31))
        self.assertEqual(wizard2.column_ids.mapped("target"), ["ref", "account", "debit", "credit"])
        self.assertEqual(len(self._import(wizard2)), 1)

    def test_short_account_code_and_off_balance(self):
        """Short codes of the previous program match the padded code; off-balance accounts are not mixed."""
        rows = [
            ["Number", "Date", "Account", "Debit", "Credit"],
            ["NC-1", "2026-01-31", "9641", 100, None],
            ["NC-1", "2026-01-31", "9421", None, 100],
        ]
        move = self._import(self._wizard("entry", rows))
        self.assertEqual(move.line_ids.account_id, self.acc_expense | self.acc_payroll)

        self.acc_891.account_type = "off_balance"
        rows = [["Account", "Debit", "Credit"], ["951210", 100, None]]
        wizard = self._wizard("opening", rows, date=date(2025, 12, 31), counterpart_account_id=self.acc_891.id)
        wizard.action_preview()
        self.assertEqual(wizard.row_ids.status, "error")
        self.assertIn("off-balance", wizard.row_ids.message)
        # a balanced opening balance has no counterpart line: the off-balance counterpart is not used
        rows = [["Account", "Debit", "Credit"], ["951210", 100, None], ["910120", None, 100]]
        wizard = self._wizard("opening", rows, date=date(2025, 12, 31), counterpart_account_id=self.acc_891.id)
        wizard.action_preview()
        self.assertEqual(wizard.error_count, 0)
        rows = [["Number", "Partner", "Account", "Unit Price"], ["F-9", "RO1234567", "989100", 100]]
        wizard = self._wizard("invoice", rows, journal_id=False)
        wizard.action_preview()
        self.assertEqual((wizard.row_ids.status, wizard.row_ids.column), ("error", "Account"))

    def test_tax_lock_date_only_for_taxed_invoices(self):
        """CA3: the tax lock date refuses taxed invoices only; an untaxed open invoice is accepted."""
        self.company_data["company"].tax_lock_date = date(2025, 12, 31)
        rows = [
            ["Number", "Invoice Date", "Partner", "Account", "Unit Price", "Taxes"],
            ["F-1", "2025-11-15", "RO1234567", "970400", 100, None],
        ]
        wizard = self._wizard("invoice", rows, journal_id=False)
        wizard.action_preview()
        self.assertEqual(wizard.error_count, 0)
        rows[1][5] = self.tax_sale.name
        wizard = self._wizard("invoice", rows, journal_id=False)
        wizard.action_preview()
        self.assertEqual(wizard.row_ids.column, "Invoice Date")

    def test_tax_name_shared_by_sale_and_purchase(self):
        """A tax name used by a sale and a purchase tax is decided by the side of the entry line."""
        sale_twin = self.tax_purchase.copy({"name": "21% shared", "type_tax_use": "sale"})
        self.tax_purchase.name = "21% shared"
        rows = [
            ["Number", "Date", "Account", "Debit", "Credit", "Taxes"],
            ["NA-2", "2026-02-10", "964100", 100, None, "21% shared"],
            ["NA-2", "2026-02-10", "970400", None, 100, "21% shared"],
        ]
        move = self._import(self._wizard("entry", rows))
        self.assertEqual(move.line_ids.filtered(lambda line: line.debit).tax_ids, self.tax_purchase)
        self.assertEqual(move.line_ids.filtered(lambda line: line.credit).tax_ids, sale_twin)

    def test_tax_type_from_vat_line_on_reversal(self):
        """A reversed sale (base and VAT on the debit side) keeps the sale tax and its refund grids."""
        acc_vat_out = self.env["account.account"].create(
            {"code": "944270", "name": "VAT collected", "account_type": "liability_current"}
        )
        sale_twin = self.tax_purchase.copy({"name": "21% twin", "type_tax_use": "sale"})
        (sale_twin.invoice_repartition_line_ids | sale_twin.refund_repartition_line_ids).filtered(
            lambda r: r.repartition_type == "tax"
        ).account_id = acc_vat_out
        self.tax_purchase.name = "21% twin"
        rows = [
            ["Number", "Date", "Account", "Partner", "Debit", "Credit", "Taxes"],
            ["ST-1", "2026-02-10", "970400", "RO1234567", 100, None, "21% twin"],
            ["ST-1", "2026-02-10", "944270", "RO1234567", 21, None, "21% twin"],
            ["ST-1", "2026-02-10", "941110", "RO1234567", None, 121, None],
        ]
        move = self._import(self._wizard("entry", rows))
        base = move.line_ids.filtered(lambda line: line.account_id == self.acc_revenue)
        vat = move.line_ids.filtered(lambda line: line.account_id == acc_vat_out)
        self.assertEqual(base.tax_ids, sale_twin)
        self.assertEqual(base.tax_tag_ids, self.tag_base_refund)
        self.assertEqual(vat.tax_line_id, sale_twin)
        self.assertEqual(vat.tax_repartition_line_id.document_type, "refund")
