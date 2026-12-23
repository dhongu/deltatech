# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from datetime import date
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestExpenses(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Basic company settings
        cls.company = cls.env.company
        cash_journal = cls.env["account.journal"].search(
            [("type", "=", "cash"), ("company_id", "=", cls.env.company.id)], limit=1
        )
        # Create accounts: Cash (5311), Cash advances (542), Expense (6xx)

        if not cash_journal:
            cash_journal = cls.env["account.journal"].create(
                {
                    "name": "Cash",
                    "code": "CASH",
                    "type": "cash",
                    "company_id": cls.company.id,
                }
            )

        cls.acc_cash = cash_journal.default_account_id

        cls.acc_542 = cls.env["account.account"].create(
            {
                "name": "Cash Advances",
                "code": "542TEST",
                "account_type": "asset_current",
            }
        )
        cls.acc_exp = cls.env["account.account"].create(
            {
                "name": "Expenses 6xx",
                "code": "625TEST",
                "account_type": "expense",
            }
        )
        cls.acc_payable = cls.env["account.account"].create(
            {
                "name": "Furnizori",
                "code": "401TEST",
                "account_type": "liability_payable",
                "reconcile": True,
            }
        )
        # Journals: cash journal uses cash account; advance/expense journal uses 542
        cls.cash_journal = cash_journal
        cls.adv_journal = cls.env["account.journal"].create(
            {
                "name": "Adv J",
                "code": "ADJ",
                "type": "general",
                "default_account_id": cls.acc_542.id,
                "company_id": cls.company.id,
            }
        )
        cls.diary_journal = cls.env["account.journal"].create(
            {
                "name": "Diem J",
                "code": "DMJ",
                "type": "general",
                "default_account_id": cls.acc_exp.id,
                "company_id": cls.company.id,
            }
        )
        # Purchase journal for vouchers
        cls.purchase_journal = cls.env["account.journal"].create(
            {
                "name": "Purch J",
                "code": "PUJ",
                "type": "purchase",
                "company_id": cls.company.id,
            }
        )
        # asigurăm țara fiscală RO (postarea moves verifică compatibilitatea taxă ↔ țară companie).
        # account_fiscal_country_id e setat EXPLICIT: în CI compania nu are plan de conturi RO, deci
        # nu derivă singură din country_id.
        cls.ro_country = cls.env.ref("base.ro")
        cls.company.write({"country_id": cls.ro_country.id, "account_fiscal_country_id": cls.ro_country.id})

        # grup de taxe cu aceeași țară ca taxele (validare account.tax: tax.country_id == group.country_id)
        cls.tax_group = cls.env["account.tax.group"].create(
            {"name": "TVA Test", "company_id": cls.company.id, "country_id": cls.ro_country.id}
        )
        # Taxa standard a modulului: TVA „pe deasupra" (price-excluded) — voucher-ul adaugă TVA peste net
        cls.tax_21 = cls.env["account.tax"].create(
            {
                "name": "TVA 21",
                "amount": 21.0,
                "amount_type": "percent",
                "price_include_override": "tax_excluded",
                "type_tax_use": "purchase",
                "company_id": cls.company.id,
                "tax_group_id": cls.tax_group.id,
                "country_id": cls.ro_country.id,
            }
        )
        # Taxă cu TVA inclus (pentru testarea ramurii de import „brut")
        cls.tax_incl_21 = cls.env["account.tax"].create(
            {
                "name": "TVA 21 incl",
                "amount": 21.0,
                "amount_type": "percent",
                "price_include_override": "tax_included",
                "type_tax_use": "purchase",
                "company_id": cls.company.id,
                "tax_group_id": cls.tax_group.id,
                "country_id": cls.ro_country.id,
            }
        )
        # Partners
        cls.employee_partner = cls.env["res.partner"].create({"name": "Angajat X"})
        cls.employee = cls.env["hr.employee"].create({"name": "Angajat X", "work_contact_id": cls.employee_partner.id})
        cls.supplier = cls.env["res.partner"].create({"name": "Furnizor Y"})
        cls.supplier.property_account_payable_id = cls.acc_payable.id

    def _lines_for_expenses(self, expenses):
        return self.env["account.move.line"].search([("move_id.expenses_deduction_id", "=", expenses.id)])

    def test_employee_deduction_smart_button(self):
        """Fișa angajatului numără deconturile și acțiunea le filtrează."""
        self.assertEqual(self.employee.expenses_deduction_count, 0)
        self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        self.employee.invalidate_recordset(["expenses_deduction_count"])
        self.assertEqual(self.employee.expenses_deduction_count, 1)
        action = self.employee.action_open_expenses_deductions()
        self.assertEqual(action["res_model"], "deltatech.expenses.deduction")
        self.assertIn(("employee_id", "=", self.employee.id), action["domain"])

    def test_supplier_payment_reconciles_open_bill(self):
        """Linia 'supplier_payment' stinge o factură furnizor deschisă din avans (reconciliere)."""
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.supplier.id,
                "invoice_date": fields.Date.today(),
                "journal_id": self.purchase_journal.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {"name": "Marfă", "price_unit": 100.0, "account_id": self.acc_exp.id, "tax_ids": [(6, 0, [])]},
                    )
                ],
            }
        )
        bill.action_post()
        self.assertEqual(bill.payment_state, "not_paid")

        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Plată furnizor",
                "amount": 100.0,
                "type": "supplier_payment",
                "partner_id": self.supplier.id,
                "expense_account_id": self.acc_exp.id,
            }
        )
        deduction.validate_expenses()
        self.assertEqual(deduction.state, "done")
        # factura furnizor este stinsă din avans, iar contul 542 se închide
        self.assertIn(bill.payment_state, ("paid", "in_payment", "reversed"))
        lines_542 = self._lines_for_expenses(deduction).filtered(lambda l: l.account_id.id == self.acc_542.id)
        self.assertAlmostEqual(sum(lines_542.mapped("debit")), sum(lines_542.mapped("credit")), places=2)

    def test_advance_without_partner_internal(self):
        """Angajat fără work_contact_id: notele de avans se generează fără partener (interne)."""
        employee_no_partner = self.env["hr.employee"].create({"name": "Angajat Intern"})
        # Odoo atribuie automat un work_contact_id la creare; îl golim ca să testăm cazul intern
        employee_no_partner.work_contact_id = False
        expenses = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": employee_no_partner.id,
                "advance": 500.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        self.assertFalse(expenses.partner_id)
        # validarea nu trebuie să arunce eroare doar pentru lipsa partenerului
        expenses.validate_advance()
        self.assertEqual(expenses.state, "advance")
        adv_lines = self._lines_for_expenses(expenses).filtered(lambda l: l.move_id.ref == expenses.number)
        self.assertTrue(adv_lines)
        self.assertFalse(any(adv_lines.mapped("partner_id")))

    def test_full_flow_advance_expense_refund_and_zero_542(self):
        # Create expenses document with advance 1000
        expenses = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 1000.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        # partner_id (related stored) se rezolvă din work_contact_id al angajatului
        self.assertEqual(expenses.partner_id, self.employee_partner)

        # onchange date sets expense date if not provided
        expenses.onchange_date_advance()
        self.assertEqual(expenses.date_expense, expenses.date_advance)

        # Validate advance: creates a move debiting 542 and crediting cash
        expenses.validate_advance()
        self.assertEqual(expenses.state, "advance")
        adv_lines = self._lines_for_expenses(expenses).filtered(lambda l: l.move_id.ref == expenses.number)
        self.assertTrue(adv_lines)
        # Ensure 542 debit 1000 and cash credit 1000 exist
        self.assertAlmostEqual(
            sum(adv_lines.filtered(lambda l: l.account_id.id == self.acc_542.id).mapped("debit")), 1000.0, places=2
        )
        self.assertAlmostEqual(
            sum(adv_lines.filtered(lambda l: l.account_id.id == self.acc_cash.id).mapped("credit")), 1000.0, places=2
        )

        # Add two expense lines totaling 800 RON, price includes 19% VAT
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": expenses.id,
                "name": "Cazare",
                "amount": 500.0,
                "tax_ids": [(6, 0, [self.tax_21.id])],
                "expense_account_id": self.acc_exp.id,
                "partner_id": self.supplier.id,
            }
        )
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": expenses.id,
                "name": "Transport",
                "amount": 300.0,
                "tax_ids": [(6, 0, [self.tax_21.id])],
                "expense_account_id": self.acc_exp.id,
                "partner_id": self.supplier.id,
            }
        )

        # Check computed amounts on lines and on document
        expenses.invalidate_recordset()
        net_total = sum(expenses.expenses_line_ids.mapped("price_subtotal"))
        tax_total = sum(expenses.expenses_line_ids.mapped("tax_amount"))
        # Be tolerant across environments: ensure internal consistency (net + tax equals vouchers amount)
        self.assertAlmostEqual(net_total + tax_total, expenses.amount_vouchers, places=2)
        self.assertGreaterEqual(tax_total, 0.0)
        # Difference is computed against the advance actually given
        self.assertAlmostEqual(expenses.difference, expenses.amount_vouchers - 1000.0, places=2)

        # Validare decont: generează chitanțe (in_receipt), note de decontare Dr 401 = Cr 542,
        # reconciliază datoriile către furnizor și înregistrează diferența
        expenses.validate_expenses()
        self.assertEqual(expenses.state, "done")

        # contul 542 se închide pentru acest decont (debit = credit)
        all_lines = self._lines_for_expenses(expenses)
        lines_542 = all_lines.filtered(lambda l: l.account_id.id == self.acc_542.id)
        debit_542 = sum(lines_542.mapped("debit"))
        credit_542 = sum(lines_542.mapped("credit"))
        self.assertAlmostEqual(debit_542, credit_542, places=2)
        self.assertGreater(debit_542, 0.0)

        # chitanțele furnizor sunt complet decontate din avans (fără sold rămas)
        vouchers = expenses.voucher_ids
        self.assertTrue(vouchers)
        self.assertTrue(all(v.payment_state in ("paid", "in_payment", "reversed") for v in vouchers))

        # Invalidarea readuce decontul în Ciornă și șterge notele generate
        expenses.invalidate_expenses()
        self.assertEqual(expenses.state, "draft")
        self.assertFalse(self._lines_for_expenses(expenses))

    def test_advance_settlement_542_line_uses_employee_partner(self):
        """Linia de 542 din decontarea avansului rămâne pe partenerul angajatului;
        doar linia de 401 e pe furnizor (tichet POPVAL-COS, pct. 1)."""
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Plată furnizor",
                "amount": 100.0,
                "type": "supplier_payment",
                "partner_id": self.supplier.id,
                "expense_account_id": self.acc_exp.id,
            }
        )
        deduction.validate_expenses()

        settlement_lines = self._lines_for_expenses(deduction).filtered(lambda l: l.name == "Decontare avans")
        lines_401 = settlement_lines.filtered(lambda l: l.account_id.id == self.acc_payable.id)
        lines_542 = settlement_lines.filtered(lambda l: l.account_id.id == self.acc_542.id)
        self.assertTrue(lines_401)
        self.assertTrue(lines_542)
        self.assertEqual(set(lines_401.mapped("partner_id.id")), {self.supplier.id})
        self.assertEqual(set(lines_542.mapped("partner_id.id")), {self.employee_partner.id})

    def test_validate_advance_rejects_second_call(self):
        """Reapelarea validate_advance peste un decont deja în Avans e respinsă (dublă contabilizare)."""
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        with self.assertRaises(UserError):
            deduction.validate_advance()

    def test_validate_expenses_rejects_second_call(self):
        """Reapelarea validate_expenses peste un decont deja Finalizat e respinsă."""
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        deduction.validate_expenses()
        with self.assertRaises(UserError):
            deduction.validate_expenses()

    def test_invalidate_requires_done_state(self):
        """invalidate_expenses respinge un decont care nu e Finalizat."""
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        with self.assertRaises(UserError):
            deduction.invalidate_expenses()

    def test_reconcile_supplier_payment_scoped_to_company(self):
        """O factură a aceluiași furnizor dintr-o altă companie NU este reconciliată din avans
        (tichet POPVAL-COS, pct. 5)."""
        company2 = self.env["res.company"].create({"name": "Compania 2 Test"})
        # contul devine utilizabil în compania 2: are nevoie de un cod propriu per companie
        self.acc_payable.write(
            {
                "company_ids": [(4, company2.id)],
                "code_mapping_ids": [(0, 0, {"company_id": company2.id, "code": "401TEST2"})],
            }
        )
        self.acc_exp.write(
            {
                "company_ids": [(4, company2.id)],
                "code_mapping_ids": [(0, 0, {"company_id": company2.id, "code": "625TEST2"})],
            }
        )
        purchase_journal2 = self.env["account.journal"].create(
            {
                "name": "Purch J2",
                "code": "PUJ2",
                "type": "purchase",
                "company_id": company2.id,
            }
        )
        bill_other_company = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.supplier.id,
                "company_id": company2.id,
                "invoice_date": fields.Date.today(),
                "journal_id": purchase_journal2.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Marfă altă companie",
                            "price_unit": 500.0,
                            "account_id": self.acc_exp.id,
                            "tax_ids": [(6, 0, [])],
                        },
                    )
                ],
            }
        )
        bill_other_company.action_post()
        self.assertEqual(bill_other_company.payment_state, "not_paid")

        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Plată furnizor",
                "amount": 100.0,
                "type": "supplier_payment",
                "partner_id": self.supplier.id,
                "expense_account_id": self.acc_exp.id,
            }
        )
        deduction.validate_expenses()
        self.assertEqual(deduction.state, "done")

        # factura din compania 2 rămâne neatinsă
        bill_other_company.invalidate_recordset(["payment_state"])
        self.assertEqual(bill_other_company.payment_state, "not_paid")

    def test_validate_expenses_price_include_tax_document_total(self):
        """Pentru taxe TVA inclus, chitanța generată la validate_expenses păstrează totalul brut
        corect — nu doar linia, ci documentul postat în întregime (tichet POPVAL-COS, pct. 2)."""
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Cazare TVA inclus",
                "amount": 121.0,
                "tax_ids": [(6, 0, [self.tax_incl_21.id])],
                "expense_account_id": self.acc_exp.id,
                "partner_id": self.supplier.id,
            }
        )
        deduction.validate_expenses()

        voucher = deduction.voucher_ids
        self.assertEqual(len(voucher), 1)
        self.assertAlmostEqual(voucher.amount_total, 121.0, places=2)
        self.assertAlmostEqual(voucher.amount_untaxed, 100.0, places=2)
        self.assertAlmostEqual(voucher.amount_tax, 21.0, places=2)

    def test_role_separation_advance_and_validate(self):
        """Doar Aprobatorul poate valida avansul; doar Contabilul poate finaliza decontul
        (tichet POPVAL-COS, pct. 6)."""
        plain_user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Angajat Test",
                    "login": "expenses_plain_user_test",
                    "email": "expenses_plain_user_test@example.com",
                    "group_ids": [(6, 0, [self.env.ref("deltatech_expenses.group_expenses_user").id])],
                }
            )
        )
        approver_user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Aprobator Test",
                    "login": "expenses_approver_user_test",
                    "email": "expenses_approver_user_test@example.com",
                    "group_ids": [(6, 0, [self.env.ref("deltatech_expenses.group_expenses_approver").id])],
                }
            )
        )
        accounting_user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Contabil Test",
                    "login": "expenses_accounting_user_test",
                    "email": "expenses_accounting_user_test@example.com",
                    "group_ids": [(6, 0, [self.env.ref("deltatech_expenses.group_expenses_accounting").id])],
                }
            )
        )

        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )

        with self.assertRaises(AccessError):
            deduction.with_user(plain_user).validate_advance()

        deduction.with_user(approver_user).validate_advance()
        self.assertEqual(deduction.state, "advance")
        self.assertEqual(deduction.approved_by_id, approver_user)

        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Cazare",
                "amount": 100.0,
                "expense_account_id": self.acc_exp.id,
                "partner_id": self.supplier.id,
            }
        )

        with self.assertRaises(AccessError):
            deduction.with_user(approver_user).validate_expenses()

        deduction.with_user(accounting_user).validate_expenses()
        self.assertEqual(deduction.state, "done")
        self.assertEqual(deduction.accounted_by_id, accounting_user)

    def test_default_account_diem_uses_company_ids(self):
        """_default_account_diem caută pe company_ids (many2many), nu pe company_id — altfel
        căutarea eșuează silențios și contul de diurnă nu se completează niciodată (tichet
        POPVAL-COS, runda 2). Companie izolată, ca să nu depindem de ce alte conturi 625% mai
        există în baza de test."""
        company_iso = self.env["res.company"].create({"name": "Diem Test Co"})
        acc_diem_iso = self.env["account.account"].create(
            {
                "name": "Cheltuieli deplasari izolat",
                "code": "625ISO",
                "account_type": "expense",
                "company_ids": [(6, 0, [company_iso.id])],
            }
        )
        result = self.env["deltatech.expenses.deduction"].with_company(company_iso)._default_account_diem()
        self.assertEqual(result, acc_diem_iso)

    def test_expenses_line_own_rule_restricts_access(self):
        """Un Angajat nu poate citi direct linia unui decont care nu îi aparține — regulă proprie
        pe modelul de linie, nu doar pe decont (tichet POPVAL-COS, runda 2)."""
        other_employee = self.env["hr.employee"].create({"name": "Alt Angajat Linie"})
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": other_employee.id,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        line = self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Cazare",
                "amount": 100.0,
                "expense_account_id": self.acc_exp.id,
                "partner_id": self.supplier.id,
            }
        )
        plain_user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Angajat Linie Test",
                    "login": "expenses_line_user_test",
                    "email": "expenses_line_user_test@example.com",
                    "group_ids": [(6, 0, [self.env.ref("deltatech_expenses.group_expenses_user").id])],
                }
            )
        )
        with self.assertRaises(AccessError):
            line.with_user(plain_user).read(["name"])

    def test_journal_entries_dr_cr_full_scenario(self):
        """Notele Dr/Cr complete pentru un decont cu avans, chitanțe (TVA pe deasupra și TVA
        inclus), plată directă furnizor și diurnă — aceleași valori ca în 19.0 după 19.0.3.4.0
        (suma liniei e brută, diferența e pe data decontului)."""
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.supplier.id,
                "invoice_date": "2026-01-10",
                "date": "2026-01-10",
                "journal_id": self.purchase_journal.id,
                "invoice_line_ids": [
                    (0, 0, {"name": "Marfă", "price_unit": 150.0, "account_id": self.acc_exp.id, "tax_ids": []})
                ],
            }
        )
        bill.action_post()
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": "2026-01-15",
                "date_expense": "2026-01-20",
                "employee_id": self.employee.id,
                "advance": 1000.0,
                "days": 2,
                "diem": 42.5,
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        deduction.validate_advance()
        line_vals = [
            ("Cazare", 500.0, self.tax_21, "expenses"),
            ("Masa TVA inclus", 121.0, self.tax_incl_21, "expenses"),
            ("Plată furnizor", 150.0, self.env["account.tax"], "supplier_payment"),
        ]
        for name, amount, taxes, line_type in line_vals:
            self.env["deltatech.expenses.deduction.line"].create(
                {
                    "expenses_deduction_id": deduction.id,
                    "date": "2026-01-18",
                    "name": name,
                    "amount": amount,
                    "tax_ids": [(6, 0, taxes.ids)],
                    "type": line_type,
                    "partner_id": self.supplier.id,
                    "expense_account_id": self.acc_exp.id,
                }
            )
        # 500 + 121 + 150 + 2 * 42.5 = 856 → diferență -144 (de restituit)
        self.assertAlmostEqual(deduction.amount, 856.0, places=2)
        self.assertAlmostEqual(deduction.difference, -144.0, places=2)
        deduction.validate_expenses()

        moves = deduction.voucher_ids | deduction.move_id
        moves |= self.env["account.move"].search([("expenses_deduction_id", "=", deduction.id)])
        partners = {
            self.employee_partner.id: "employee",
            self.supplier.id: "supplier",
        }
        accounts = {
            self.acc_cash.id: "cash",
            self.acc_542.id: "542",
            self.acc_exp.id: "6xx",
            self.acc_payable.id: "401",
        }
        journals = {
            self.cash_journal.id: "cash",
            self.adv_journal.id: "adv",
            self.diary_journal.id: "diem",
        }

        def journal_key(journal):
            return journals.get(journal.id) or journal.type

        result = sorted(
            (
                str(aml.date),
                journal_key(aml.journal_id),
                accounts.get(aml.account_id.id, aml.account_id.code),
                partners.get(aml.partner_id.id, aml.partner_id.name or ""),
                round(aml.debit, 2),
                round(aml.credit, 2),
            )
            for aml in moves.line_ids
        )
        # Referința: aceleași valori obținute rulând scenariul pe 19.0. Taxa de test nu are cont
        # de TVA în repartiție, deci TVA-ul ajunge pe contul de cheltuială (6xx).
        expected = sorted(
            [
                # avans: Dr 542 = Cr casă
                ("2026-01-15", "cash", "542", "employee", 1000.0, 0.0),
                ("2026-01-15", "cash", "cash", "employee", 0.0, 1000.0),
                # diferența de restituit (856 - 1000): Dr casă = Cr 542 (pe data decontului)
                ("2026-01-20", "cash", "cash", "employee", 144.0, 0.0),
                ("2026-01-20", "cash", "542", "employee", 0.0, 144.0),
                # chitanțe: Cazare 500 brut = 413,22 + TVA 86,78 (taxă pe deasupra, extrasă din
                # brut), Masă 100 + TVA 21 (inclus)
                ("2026-01-18", "purchase", "6xx", "supplier", 413.22, 0.0),
                ("2026-01-18", "purchase", "6xx", "supplier", 86.78, 0.0),
                ("2026-01-18", "purchase", "401", "supplier", 0.0, 500.0),
                ("2026-01-18", "purchase", "6xx", "supplier", 100.0, 0.0),
                ("2026-01-18", "purchase", "6xx", "supplier", 21.0, 0.0),
                ("2026-01-18", "purchase", "401", "supplier", 0.0, 121.0),
                # decontare din avans: Dr 401 (furnizor) = Cr 542 (angajat), per chitanță și plată directă
                ("2026-01-18", "adv", "401", "supplier", 500.0, 0.0),
                ("2026-01-18", "adv", "542", "employee", 0.0, 500.0),
                ("2026-01-18", "adv", "401", "supplier", 121.0, 0.0),
                ("2026-01-18", "adv", "542", "employee", 0.0, 121.0),
                ("2026-01-18", "adv", "401", "supplier", 150.0, 0.0),
                ("2026-01-18", "adv", "542", "employee", 0.0, 150.0),
                # diurnă: Dr 625 = Cr 542
                ("2026-01-20", "diem", "6xx", "employee", 85.0, 0.0),
                ("2026-01-20", "diem", "542", "employee", 0.0, 85.0),
            ]
        )
        self.maxDiff = None
        self.assertEqual(result, expected)
        # 542 închis pe angajat, chitanțele și factura deschisă stinse din avans
        lines_542 = moves.line_ids.filtered(lambda aml: aml.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("balance")), 0.0, places=2)
        self.assertTrue(all(v.payment_state in ("paid", "in_payment") for v in deduction.voucher_ids))
        self.assertTrue(bill.payment_state in ("paid", "in_payment"))

    def test_report_renders(self):
        """Raportul de decont se randează (QWeb server-side, fără t-esc ignorat)."""
        deduction = self.env["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "advance": 100.0,
                "days": 1,
                "travel_order": "OD-1",
                "journal_id": self.cash_journal.id,
                "expense_journal_id": self.adv_journal.id,
                "journal_diem_id": self.diary_journal.id,
                "account_diem_id": self.acc_exp.id,
            }
        )
        self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Cazare",
                "amount": 100.0,
                "partner_id": self.supplier.id,
                "expense_account_id": self.acc_exp.id,
            }
        )
        html, _report_type = self.env["ir.actions.report"]._render_qweb_html(
            "deltatech_expenses.action_report_deltatech_expenses_deduction", deduction.ids
        )
        html = html.decode() if isinstance(html, bytes) else str(html)
        self.assertIn("Decont cheltuieli", html)
        # 2 documente (linia + diurna) → ramura cu numărul afișat prin t-out
        self.assertIn("acte justificative specificate", html)
        self.assertIn("OD-1", html)

    def _new_deduction(self, advance, **vals):
        values = {
            "date_advance": fields.Date.today(),
            "employee_id": self.employee.id,
            "advance": advance,
            "journal_id": self.cash_journal.id,
            "expense_journal_id": self.adv_journal.id,
            "journal_diem_id": self.diary_journal.id,
            "account_diem_id": self.acc_exp.id,
        }
        values.update(vals)
        deduction = self.env["deltatech.expenses.deduction"].create(values)
        deduction.validate_advance()
        return deduction

    def _new_line(self, deduction, amount, taxes=None, **vals):
        values = {
            "expenses_deduction_id": deduction.id,
            "name": "Cheltuială",
            "amount": amount,
            "tax_ids": [(6, 0, (taxes or self.env["account.tax"]).ids)],
            "expense_account_id": self.acc_exp.id,
            "partner_id": self.supplier.id,
        }
        values.update(vals)
        return self.env["deltatech.expenses.deduction.line"].create(values)

    def test_totals_follow_line_amount_edit_in_same_env(self):
        """Totalurile citite înainte de editarea unei linii se recalculează fără invalidare manuală."""
        deduction = self._new_deduction(100.0)
        line = self._new_line(deduction, 100.0)
        self.assertAlmostEqual(deduction.difference, 0.0, places=2)
        line.amount = 200.0
        self.assertAlmostEqual(deduction.amount_vouchers, 200.0, places=2)
        self.assertAlmostEqual(deduction.difference, 100.0, places=2)

    def test_supplier_payment_line_account_from_partner(self):
        """Linia „Plată furnizor" ia contul de datorii al furnizorului (401); revenită pe „Cheltuială",
        primește din nou contul implicit de cheltuieli."""
        deduction = self._new_deduction(100.0)
        line = self.env["deltatech.expenses.deduction.line"].create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Plată factură",
                "amount": 100.0,
                "partner_id": self.supplier.id,
                "type": "supplier_payment",
            }
        )
        self.assertEqual(line.expense_account_id, self.acc_payable)
        line.type = "expenses"
        self.assertTrue(line.expense_account_id)
        self.assertNotEqual(line.expense_account_id.account_type, "liability_payable")
        line.expense_account_id = self.acc_exp
        line.type = "supplier_payment"
        self.assertEqual(line.expense_account_id, self.acc_payable)

    def test_supplier_payment_line_without_vat(self):
        """Pe „Plată furnizor" TVA-ul nu se calculează (factura îl are deja): suma plătită e totalul liniei."""
        deduction = self._new_deduction(121.0)
        line = self._new_line(deduction, 121.0, taxes=self.tax_21, type="supplier_payment")
        self.assertAlmostEqual(line.tax_amount, 0.0)
        self.assertAlmostEqual(line.price_subtotal, 121.0)
        deduction.validate_expenses()
        lines = self._lines_for_expenses(deduction)
        self.assertFalse(lines.filtered(lambda l: l.tax_line_id))
        payable = lines.filtered(lambda l: l.account_id == self.acc_payable and l.debit)
        self.assertAlmostEqual(sum(payable.mapped("debit")), 121.0)

    def test_supplier_payment_settles_oldest_bill_first(self):
        """O plată directă care nu acoperă toate facturile deschise ale furnizorului o stinge
        întâi pe cea mai veche (ordinea implicită a liniilor contabile e de la cea mai nouă)."""
        today = fields.Date.today()
        bills = self.env["account.move"]
        for days in (60, 10):
            bills |= self.env["account.move"].create(
                {
                    "move_type": "in_invoice",
                    "partner_id": self.supplier.id,
                    "invoice_date": fields.Date.subtract(today, days=days),
                    "journal_id": self.purchase_journal.id,
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "name": "Marfă",
                                "price_unit": 200.0,
                                "account_id": self.acc_exp.id,
                                "tax_ids": [(6, 0, [])],
                            },
                        )
                    ],
                }
            )
        bills.action_post()
        old_bill, new_bill = bills
        deduction = self._new_deduction(300.0)
        self._new_line(deduction, 300.0, type="supplier_payment")
        deduction.validate_expenses()
        self.assertIn(old_bill.payment_state, ("paid", "in_payment"))
        self.assertAlmostEqual(new_bill.amount_residual, 100.0, places=2)

    def _bill(self, amount, days=0, currency=None, partner=None):
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": (partner or self.supplier).id,
                "invoice_date": fields.Date.subtract(fields.Date.today(), days=days),
                "journal_id": self.purchase_journal.id,
                "currency_id": (currency or self.company.currency_id).id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {"name": "Marfă", "price_unit": amount, "account_id": self.acc_exp.id, "tax_ids": [(6, 0, [])]},
                    )
                ],
            }
        )
        bill.action_post()
        return bill

    def _other_company_bill(self, company, journal):
        partner = self.supplier.with_company(company)
        partner.property_account_payable_id = (
            self.env["account.account"]
            .with_company(company)
            .create({"name": "Furnizori B", "code": "401B", "account_type": "liability_payable", "reconcile": True})
        )
        expense = (
            self.env["account.account"]
            .with_company(company)
            .create({"name": "Cheltuieli B", "code": "628B", "account_type": "expense"})
        )
        bill = (
            self.env["account.move"]
            .with_company(company)
            .create(
                {
                    "move_type": "in_invoice",
                    "partner_id": self.supplier.id,
                    "invoice_date": fields.Date.today(),
                    "journal_id": journal.id,
                    "invoice_line_ids": [
                        (0, 0, {"name": "Marfă", "price_unit": 50.0, "account_id": expense.id, "tax_ids": [(6, 0, [])]})
                    ],
                }
            )
        )
        bill.action_post()
        return bill

    def _allocate(self, line, bill, amount):
        return self.env["deltatech.expenses.deduction.allocation"].create(
            {"line_id": line.id, "move_id": bill.id, "amount": amount}
        )

    def test_supplier_payment_settles_chosen_bill(self):
        """Cu o factură aleasă pe linie, plata o stinge pe ea, nu pe cea mai veche."""
        old_bill = self._bill(200.0, days=60)
        new_bill = self._bill(200.0, days=10)
        deduction = self._new_deduction(200.0)
        line = self._new_line(deduction, 200.0, type="supplier_payment")
        self._allocate(line, new_bill, 200.0)
        deduction.validate_expenses()
        self.assertIn(new_bill.payment_state, ("paid", "in_payment"))
        self.assertEqual(old_bill.payment_state, "not_paid")
        # plata apare în widget-ul facturii, cu referința decontului
        self.assertEqual(new_bill._get_reconciled_amls().move_id.ref, deduction.number)

    def test_supplier_payment_partial_allocation_rest_on_payable(self):
        """Plată 300 cu 50 alocați pe o factură de 200 și 100 pe alta: prima rămâne parțial plătită,
        a doua plătită, iar restul de 150 e avans la furnizor (Dr 4092 = Cr 401), fără să stingă alte facturi."""
        acc_4092 = self.env["account.account"].create(
            {"name": "Furnizori-debitori servicii", "code": "4092TEST", "account_type": "asset_current"}
        )
        bill_a = self._bill(200.0, days=30)
        bill_b = self._bill(100.0, days=20)
        other_bill = self._bill(500.0, days=90)
        deduction = self._new_deduction(300.0)
        line = self._new_line(deduction, 300.0, type="supplier_payment")
        self._allocate(line, bill_a, 50.0)
        self._allocate(line, bill_b, 100.0)
        self.assertAlmostEqual(line.allocated_amount, 150.0, places=2)
        deduction.validate_expenses()
        self.assertEqual(bill_a.payment_state, "partial")
        self.assertAlmostEqual(bill_a.amount_residual, 150.0, places=2)
        self.assertIn(bill_b.payment_state, ("paid", "in_payment"))
        self.assertEqual(other_bill.payment_state, "not_paid")
        lines = self._lines_for_expenses(deduction)
        payable = lines.filtered(lambda l: l.account_id == self.acc_payable)
        self.assertAlmostEqual(sum(payable.mapped("debit")), 300.0, places=2)
        self.assertAlmostEqual(sum(payable.mapped("balance")), 150.0, places=2)  # 300 plată − 150 reclasificat
        self.assertTrue(all(payable.filtered(lambda l: l.debit).mapped("reconciled")))
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.account_id == acc_4092).mapped("debit")), 150.0)
        lines_542 = self._lines_for_expenses(deduction).filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("credit")), 300.0, places=2)

    def test_supplier_payment_allocation_checks(self):
        """Alocarea nu poate depăși restul de plată al facturii, nici suma plătită, și e permisă doar
        pe o linie de plată furnizor."""
        bill = self._bill(100.0)
        big_bill = self._bill(500.0)
        deduction = self._new_deduction(300.0)
        line = self._new_line(deduction, 300.0, type="supplier_payment")
        allocation = self._allocate(line, bill, 150.0)
        with self.assertRaises(UserError):
            deduction.validate_expenses()
        allocation.move_id = big_bill
        allocation.amount = 400.0
        with self.assertRaises(UserError):
            deduction.validate_expenses()
        expense_line = self._new_line(deduction, 10.0)
        with self.assertRaises(ValidationError):
            self._allocate(expense_line, bill, 10.0)

    def test_allocation_move_to_locked_deduction_is_refused(self):
        """EXPENSES-001: o alocare nu poate fi mutată pe o linie dintr-un decont finalizat/anulat."""
        accountant = self._expenses_user(
            "expenses_3975_accountant",
            ["deltatech_expenses.group_expenses_accounting", "account.group_account_invoice"],
        )
        bill = self._bill(100.0)
        open_line = self._new_line(self._new_deduction(100.0), 100.0, type="supplier_payment")
        allocation = self._allocate(open_line, bill, 50.0)
        for state in ("done", "cancel"):
            locked = self._new_deduction(100.0)
            locked_line = self._new_line(locked, 100.0, type="supplier_payment")
            locked.sudo().write({"state": state})
            with self.assertRaises(UserError):
                allocation.with_user(accountant).write({"line_id": locked_line.id})
            self.assertEqual(allocation.line_id, open_line)
        free_line = self._new_line(self._new_deduction(100.0), 100.0, type="supplier_payment")
        allocation.with_user(accountant).write({"line_id": free_line.id})
        self.assertEqual(allocation.line_id, free_line)

    def test_supplier_payment_allocation_rejects_refund(self):
        """O rambursare de la furnizor (in_refund) nu poate fi stinsă de o plată din avans."""
        refund = self.env["account.move"].create(
            {
                "move_type": "in_refund",
                "partner_id": self.supplier.id,
                "invoice_date": fields.Date.today(),
                "journal_id": self.purchase_journal.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {"name": "Retur", "price_unit": 50.0, "account_id": self.acc_exp.id, "tax_ids": [(6, 0, [])]},
                    )
                ],
            }
        )
        refund.action_post()
        deduction = self._new_deduction(100.0)
        line = self._new_line(deduction, 100.0, type="supplier_payment")
        self._allocate(line, refund, 50.0)
        with self.assertRaises(UserError):
            deduction.validate_expenses()

    def test_supplier_payment_bill_allocated_once_per_line(self):
        """Aceeași factură nu poate fi alocată de două ori pe o linie (ar depăși restul de plată)."""
        bill = self._bill(100.0)
        deduction = self._new_deduction(300.0)
        line = self._new_line(deduction, 300.0, type="supplier_payment")
        self._allocate(line, bill, 100.0)
        with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"):
            self._allocate(line, bill, 100.0)

    def test_supplier_payment_bill_allocated_on_two_lines_over_amount_due(self):
        """Aceeași factură pe două linii de plată ale decontului nu poate depăși restul ei de plată."""
        bill = self._bill(100.0)
        deduction = self._new_deduction(200.0)
        self._allocate(self._new_line(deduction, 100.0, type="supplier_payment"), bill, 80.0)
        self._allocate(self._new_line(deduction, 100.0, type="supplier_payment"), bill, 80.0)
        with self.assertRaises(UserError):
            deduction.validate_expenses()
        self.assertEqual(bill.payment_state, "not_paid")

    def test_supplier_payment_bill_of_other_company_rejected(self):
        """Factura altei companii e respinsă la salvarea alocării, nu abia la validare."""
        other_company = self.env["res.company"].create({"name": "Altă companie"})
        self.env.user.company_ids |= other_company
        other_journal = self.env["account.journal"].create(
            {"name": "Purch B", "code": "PUB", "type": "purchase", "company_id": other_company.id}
        )
        other_bill = self._other_company_bill(other_company, other_journal)
        deduction = self._new_deduction(100.0)
        line = self._new_line(deduction, 100.0, type="supplier_payment")
        allocation = self._allocate(line, self._bill(100.0), 100.0)
        with self.assertRaises(UserError):
            allocation.move_id = other_bill

    def test_supplier_payment_default_allocation_amount(self):
        """La alegerea facturii, suma implicită e restul de plată, limitat la suma încă nealocată."""
        bill = self._bill(500.0)
        deduction = self._new_deduction(300.0)
        line = self._new_line(deduction, 300.0, type="supplier_payment")
        allocation = self.env["deltatech.expenses.deduction.allocation"].new({"line_id": line.id, "move_id": bill.id})
        allocation._onchange_move_id()
        self.assertAlmostEqual(allocation.amount, 300.0, places=2)

    def test_supplier_payment_contact_person_settles_company_bill(self):
        """Linia cu o persoană de contact a furnizorului stinge facturile firmei (commercial partner)."""
        contact = self.env["res.partner"].create({"name": "Ion Contact", "parent_id": self.supplier.id})
        bill = self._bill(100.0)
        deduction = self._new_deduction(100.0)
        self._new_line(deduction, 100.0, type="supplier_payment", partner_id=contact.id)
        deduction.validate_expenses()
        self.assertIn(bill.payment_state, ("paid", "in_payment"))

    def test_supplier_payment_invalidate_restores_bills(self):
        """La invalidarea decontului reconcilierile se desfac, iar facturile revin la neplătite;
        alocările rămân pe linie pentru o nouă validare."""
        bill = self._bill(200.0)
        deduction = self._new_deduction(200.0)
        line = self._new_line(deduction, 200.0, type="supplier_payment")
        self._allocate(line, bill, 120.0)
        deduction.validate_expenses()
        self.assertEqual(bill.payment_state, "partial")
        deduction.invalidate_expenses()
        self.assertEqual(bill.payment_state, "not_paid")
        self.assertAlmostEqual(bill.amount_residual, 200.0, places=2)
        self.assertEqual(line.allocation_ids.move_id, bill)

    def test_foreign_currency_supplier_payment_allocation_exchange_difference(self):
        """Factură de 100 în valută la 5,00, plătită din avansul în aceeași valută la 5,10: factura e
        plătită integral în valută, iar diferența de curs de 10 lei ajunge pe 665."""
        foreign = self._foreign_currency(self.company)
        journal = self._foreign_cash_journal(foreign)
        acc_765 = self.env["account.account"].create(
            {"name": "Venituri diferențe curs", "code": "765TEST", "account_type": "income_other"}
        )
        acc_665 = self.env["account.account"].create(
            {"name": "Cheltuieli diferențe curs", "code": "665TEST", "account_type": "expense"}
        )
        self.company.write(
            {"income_currency_exchange_account_id": acc_765.id, "expense_currency_exchange_account_id": acc_665.id}
        )
        if not self.company.currency_exchange_journal_id:
            self.company.currency_exchange_journal_id = self.env["account.journal"].create(
                {"name": "Diferențe curs", "code": "EXCH", "type": "general", "company_id": self.company.id}
            )
        bill_date = fields.Date.subtract(fields.Date.today(), days=10)
        self._set_rate(foreign, bill_date, 5.0)
        self._set_rate(foreign, fields.Date.today(), 5.1)
        bill = self._bill(100.0, days=10, currency=foreign)
        self.assertAlmostEqual(bill.amount_total_signed, -500.0, places=2)
        deduction = self._new_deduction(
            100.0, journal_id=journal.id, date_advance=fields.Date.today(), date_expense=fields.Date.today()
        )
        line = self._new_line(deduction, 100.0, type="supplier_payment", date=fields.Date.today())
        self._allocate(line, bill, 100.0)
        deduction.validate_expenses()
        self.assertIn(bill.payment_state, ("paid", "in_payment"))
        exchange_lines = self.env["account.move.line"].search([("account_id", "=", acc_665.id)])
        self.assertAlmostEqual(sum(exchange_lines.mapped("debit")), 10.0, places=2)

    def _foreign_currency(self, company):
        """An active currency different from the company currency, with a rate far from 1."""
        currency = (
            self.env["res.currency"]
            .with_context(active_test=False)
            .search([("id", "!=", company.currency_id.id), ("name", "in", ["EUR", "USD", "CHF"])], limit=1)
        )
        currency.active = True
        self.env["res.currency.rate"].create(
            {"currency_id": currency.id, "rate": 0.2, "name": fields.Date.today(), "company_id": company.id}
        )
        return currency

    def test_line_currency_is_company_currency(self):
        """EXPENSES-002: a currency sent with the line is ignored, the line is in the company currency
        of the deduction, so totals and posting add only amounts in the same currency."""
        foreign = self._foreign_currency(self.company)
        deduction = self._new_deduction(200.0)
        # tax included: the receipt total (121) is the line amount, whatever the tax computation of the line
        line = self._new_line(deduction, 121.0, self.tax_incl_21, currency_id=foreign.id)
        self.assertEqual(line.currency_id, self.company.currency_id)
        self.assertEqual(deduction.currency_id, self.company.currency_id)
        line.write({"currency_id": foreign.id})
        self.assertEqual(line.currency_id, self.company.currency_id)
        self.assertAlmostEqual(deduction.amount_vouchers, 121.0, places=2)
        deduction.validate_expenses()
        voucher = deduction.voucher_ids
        self.assertEqual(voucher.currency_id, self.company.currency_id)
        self.assertAlmostEqual(voucher.amount_total, 121.0, places=2)
        lines_542 = self._lines_for_expenses(deduction).filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("debit")), sum(lines_542.mapped("credit")), places=2)

    def test_line_currency_follows_deduction_company(self):
        """EXPENSES-002: the line currency comes from the deduction company, not from the main company
        of the user (who works in another allowed company)."""
        foreign = self._foreign_currency(self.company)
        company_b = self.env["res.company"].create({"name": "Expenses company B", "currency_id": foreign.id})
        self.env.user.company_ids |= company_b
        self.assertEqual(self.env.user.company_id, self.company)
        env_b = self.env(context=dict(self.env.context, allowed_company_ids=[company_b.id, self.company.id]))
        account_b = env_b["account.account"].create(
            {"name": "Cash B", "code": "5311B", "account_type": "asset_cash", "company_ids": [(6, 0, company_b.ids)]}
        )
        journal_b = env_b["account.journal"].create(
            {
                "name": "Cash B",
                "code": "CSHB",
                "type": "general",
                "company_id": company_b.id,
                "default_account_id": account_b.id,
            }
        )
        deduction = env_b["deltatech.expenses.deduction"].create(
            {
                "date_advance": fields.Date.today(),
                "employee_id": self.employee.id,
                "company_id": company_b.id,
                "journal_id": journal_b.id,
                "account_diem_id": account_b.id,
            }
        )
        line = env_b["deltatech.expenses.deduction.line"].create(
            {"expenses_deduction_id": deduction.id, "name": "Taxi", "amount": 50.0, "expense_account_id": account_b.id}
        )
        self.assertEqual(deduction.currency_id, foreign)
        self.assertEqual(line.currency_id, foreign)
        self.assertAlmostEqual(deduction.amount_vouchers, 50.0, places=2)

    # EXPENSES-001 — tranzițiile de stare și decontul finalizat sunt protejate pe server

    def _expenses_user(self, login, group_xmlids):
        groups = [self.env.ref(xmlid).id for xmlid in group_xmlids]
        return (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create({"name": login, "login": login, "email": f"{login}@example.com", "group_ids": [(6, 0, groups)]})
        )

    def _deduction_vals(self, advance=100.0):
        return {
            "date_advance": fields.Date.today(),
            "employee_id": self.employee.id,
            "advance": advance,
            "journal_id": self.cash_journal.id,
            "expense_journal_id": self.adv_journal.id,
            "journal_diem_id": self.diary_journal.id,
            "account_diem_id": self.acc_exp.id,
        }

    def test_user_without_role_cannot_write_state(self):
        """Un utilizator fără rol de Aprobator/Contabil nu schimbă starea prin write/create."""
        plain_user = self._expenses_user("expenses_001_plain", ["deltatech_expenses.group_expenses_user"])
        self.employee.user_id = plain_user
        # decontul îl introduce contabilul; angajatul îl poate doar citi/edita pe al său
        deduction = self.env["deltatech.expenses.deduction"].create(self._deduction_vals())
        self.assertEqual(deduction.state, "draft")
        for vals in (
            {"state": "advance"},
            {"state": "done"},
            {"state": "cancel"},
            {"approved_by_id": plain_user.id},
            {"accounted_by_id": plain_user.id},
        ):
            with self.assertRaises(UserError):
                deduction.with_user(plain_user).write(vals)
        self.assertEqual(deduction.state, "draft")
        with self.assertRaises(UserError):
            self.env["deltatech.expenses.deduction"].with_user(plain_user).create(
                dict(self._deduction_vals(), state="done")
            )
        with self.assertRaises(AccessError):
            deduction.with_user(plain_user).cancel_expenses()
        # câmpurile fără efect de flux rămân editabile în ciornă
        deduction.with_user(plain_user).write({"advance": 150.0, "note": "ok"})
        self.assertEqual(deduction.advance, 150.0)

    def test_finalized_deduction_is_locked_for_accountant(self):
        """Decontul finalizat nu își mai schimbă sumele/liniile prin write; contabilul lucrează
        normal prin flux (avans, linii, validare, invalidare, revalidare)."""
        account_group = "account.group_account_invoice"
        approver = self._expenses_user(
            "expenses_001_approver", ["deltatech_expenses.group_expenses_approver", account_group]
        )
        accountant = self._expenses_user(
            "expenses_001_accountant", ["deltatech_expenses.group_expenses_accounting", account_group]
        )
        Deduction = self.env["deltatech.expenses.deduction"].with_user(accountant)
        Line = self.env["deltatech.expenses.deduction.line"].with_user(accountant)

        deduction = Deduction.create(self._deduction_vals())
        deduction.write({"travel_order": "OD-1", "advance": 200.0})
        deduction.with_user(approver).validate_advance()
        self.assertEqual(deduction.state, "advance")
        line = Line.create(
            {
                "expenses_deduction_id": deduction.id,
                "name": "Cazare",
                "amount": 150.0,
                "expense_account_id": self.acc_exp.id,
                "partner_id": self.supplier.id,
            }
        )
        line.write({"amount": 180.0})
        deduction.with_user(accountant).validate_expenses()
        self.assertEqual(deduction.state, "done")
        posted_lines = self._lines_for_expenses(deduction)

        # decont finalizat: sumele, liniile și datele contabile nu se mai modifică prin write
        with self.assertRaises(UserError):
            deduction.with_user(accountant).write({"advance": 500.0})
        with self.assertRaises(UserError):
            deduction.with_user(accountant).write({"days": 3, "diem": 50.0})
        with self.assertRaises(UserError):
            deduction.with_user(accountant).write({"expenses_line_ids": [(1, line.id, {"amount": 1.0})]})
        with self.assertRaises(UserError):
            deduction.with_user(accountant).write({"state": "draft"})
        with self.assertRaises(UserError):
            line.with_user(accountant).write({"amount": 1.0})
        with self.assertRaises(UserError):
            Line.create({"expenses_deduction_id": deduction.id, "name": "Taxi", "amount": 10.0})
        with self.assertRaises(UserError):
            line.with_user(accountant).unlink()
        with self.assertRaises(UserError):
            deduction.with_user(accountant).cancel_expenses()
        self.assertEqual(deduction.advance, 200.0)
        self.assertAlmostEqual(line.amount, 180.0, places=2)
        self.assertEqual(self._lines_for_expenses(deduction), posted_lines)
        # câmpurile informative rămân editabile
        deduction.with_user(accountant).write({"note": "verificat"})

        # corecția trece prin invalidare: în ciornă liniile se pot modifica și decontul se revalidează
        deduction.with_user(accountant).invalidate_expenses()
        self.assertEqual(deduction.state, "draft")
        line.with_user(accountant).write({"amount": 120.0})
        deduction.with_user(approver).validate_advance()
        deduction.with_user(accountant).validate_expenses()
        self.assertEqual(deduction.state, "done")

    def test_invalidate_reviewed_entries_without_accountant_review_rights(self):
        """Port of 19.0.3.12.2: with document review on, a Billing-only expense accountant can still
        invalidate: resetting the reviewed entries to draft runs with full rights (env.su)."""
        self.company.set_to_review_documents = True
        accountant = self._expenses_user(
            "expenses_review_accountant",
            ["deltatech_expenses.group_expenses_accounting", "account.group_account_invoice"],
        )
        self.assertFalse(accountant.has_group("account.group_account_user"))
        deduction = self._new_deduction(200.0)
        self._new_line(deduction, 150.0)
        deduction.validate_expenses()
        moves = self._lines_for_expenses(deduction).move_id
        self.assertTrue(moves)
        moves.write({"review_state": "reviewed"})
        # precondition: without full rights this user may not reset a reviewed entry to draft
        with self.assertRaisesRegex(AccessError, "reviewed by accountants"), self.env.cr.savepoint():
            moves[0].with_user(accountant).button_draft()

        deduction.with_user(accountant).invalidate_expenses()

        self.assertEqual(deduction.state, "draft")
        self.assertFalse(self._lines_for_expenses(deduction).move_id.filtered(lambda m: m.state == "posted"))

    def test_superuser_and_cancel_draft_not_blocked(self):
        """sudo/superuser nu este blocat; contabilul anulează un decont în ciornă."""
        accountant = self._expenses_user(
            "expenses_001_cancel", ["deltatech_expenses.group_expenses_accounting", "account.group_account_invoice"]
        )
        deduction = self.env["deltatech.expenses.deduction"].create(self._deduction_vals())
        deduction.with_user(accountant).cancel_expenses()
        self.assertEqual(deduction.state, "cancel")
        deduction.sudo().write({"advance": 50.0, "state": "draft"})
        self.assertEqual(deduction.state, "draft")

    def test_advance_entry_fields_locked_in_advance_state(self):
        """Cu nota de avans postată, avansul, jurnalele, data avansului, angajatul și compania nu se
        mai modifică prin write; liniile și diurna rămân editabile, iar corecția avansului trece
        prin invalidare."""
        account_group = "account.group_account_invoice"
        approver = self._expenses_user(
            "expenses_001_adv_approver", ["deltatech_expenses.group_expenses_approver", account_group]
        )
        accountant = self._expenses_user(
            "expenses_001_adv_accountant", ["deltatech_expenses.group_expenses_accounting", account_group]
        )
        other_employee = self.env["hr.employee"].create({"name": "Angajat Z"})
        other_cash = self.env["account.journal"].create(
            {"name": "Cash 2", "code": "CSH2", "type": "cash", "company_id": self.company.id}
        )
        deduction = self.env["deltatech.expenses.deduction"].with_user(accountant).create(self._deduction_vals(1000.0))
        deduction.with_user(approver).validate_advance()
        self.assertEqual(deduction.state, "advance")
        advance_lines = self._lines_for_expenses(deduction)
        self.assertAlmostEqual(sum(advance_lines.mapped("debit")), 1000.0, places=2)

        for vals in (
            {"advance": 1500.0},
            {"journal_id": other_cash.id},
            {"expense_journal_id": self.diary_journal.id},
            {"date_advance": fields.Date.add(fields.Date.today(), days=-1)},
            {"employee_id": other_employee.id},
        ):
            with self.assertRaises(UserError):
                deduction.with_user(accountant).write(vals)
        self.assertEqual(deduction.advance, 1000.0)
        self.assertEqual(deduction.employee_id, self.employee)

        # liniile, diurna și zilele rămân editabile în Avans
        deduction.with_user(accountant).write({"days": 2, "diem": 50.0})
        line = (
            self.env["deltatech.expenses.deduction.line"]
            .with_user(accountant)
            .create(
                {
                    "expenses_deduction_id": deduction.id,
                    "name": "Cazare",
                    "amount": 1100.0,
                    "expense_account_id": self.acc_exp.id,
                    "partner_id": self.supplier.id,
                }
            )
        )
        line.write({"amount": 1200.0})
        deduction.with_user(accountant).write({"days": 0})

        # fluxul complet: Validează → Invalidează → corectare avans → Avans → Validează
        deduction.with_user(accountant).validate_expenses()
        self.assertEqual(deduction.state, "done")
        deduction.with_user(accountant).invalidate_expenses()
        self.assertEqual(deduction.state, "draft")
        deduction.with_user(accountant).write({"advance": 1500.0})
        deduction.with_user(approver).validate_advance()
        deduction.with_user(accountant).validate_expenses()
        self.assertEqual(deduction.state, "done")
        lines_542 = self._lines_for_expenses(deduction).filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("debit")), sum(lines_542.mapped("credit")), places=2)

    def test_amount_is_gross_with_tax_excluded(self):
        """Suma liniei e mereu brută (de pe bon), chiar și cu o taxă „pe deasupra": baza și TVA-ul
        se extrag din ea, iar chitanța generată are totalul egal cu suma de pe bon."""
        deduction = self._new_deduction(200.0)
        line = self._new_line(deduction, 121.0, self.tax_21)
        self.assertAlmostEqual(line.price_subtotal, 100.0, places=2)
        self.assertAlmostEqual(line.tax_amount, 21.0, places=2)
        self.assertAlmostEqual(deduction.amount_vouchers, 121.0, places=2)
        deduction.validate_expenses()
        voucher = deduction.voucher_ids
        self.assertEqual(len(voucher), 1)
        self.assertAlmostEqual(voucher.amount_untaxed, 100.0, places=2)
        self.assertAlmostEqual(voucher.amount_tax, 21.0, places=2)
        self.assertAlmostEqual(voucher.amount_total, 121.0, places=2)

    def test_receipt_rounding_preserves_gross_and_does_not_pay_a_difference(self):
        deduction = self._new_deduction(199.85)
        line = self._new_line(deduction, 199.85, self.tax_21)
        self.assertAlmostEqual(line.price_subtotal, 165.17, places=2)
        self.assertAlmostEqual(line.tax_amount, 34.68, places=2)
        self.assertAlmostEqual(deduction.difference, 0.0, places=2)

        deduction.validate_expenses()

        voucher = deduction.voucher_ids
        voucher.ensure_one()
        self.assertEqual(deduction.state, "done")
        self.assertEqual(voucher.state, "posted")
        self.assertAlmostEqual(voucher.amount_untaxed, 165.17, places=2)
        self.assertAlmostEqual(voucher.amount_tax, 34.68, places=2)
        self.assertAlmostEqual(voucher.amount_total, 199.85, places=2)
        lines = self._lines_for_expenses(deduction)
        cash = lines.filtered(lambda line: line.account_id == self.acc_cash)
        self.assertEqual(len(cash), 1)
        self.assertAlmostEqual(cash.credit, 199.85, places=2)
        advance = lines.filtered(lambda line: line.account_id == self.acc_542)
        self.assertAlmostEqual(sum(advance.mapped("balance")), 0.0, places=2)

    def test_receipt_rounding_refuses_a_receipt_that_does_not_match_the_line(self):
        """The one-cent correction applies only to a receipt that matches the line: same base, same
        tax group and at most one cent of difference; otherwise the validation stops."""
        deduction = self._new_deduction(199.85)
        line = self._new_line(deduction, 199.85, self.tax_21)
        other_group = self.env["account.tax.group"].create(
            {"name": "TVA Test 2", "company_id": self.company.id, "country_id": self.ro_country.id}
        )
        other_tax = self.tax_21.copy({"name": "TVA 21 alt grup", "tax_group_id": other_group.id})
        cases = {
            "other base": (165.16, self.tax_21),
            "other tax group": (165.17, other_tax),
            "more than one cent": (160.0, self.tax_21),
        }
        for label, (price_unit, tax) in cases.items():
            with self.subTest(label):
                voucher = self.env["account.move"].create(
                    {
                        "partner_id": self.supplier.id,
                        "move_type": "in_receipt",
                        "invoice_date": line.date,
                        "journal_id": self.purchase_journal.id,
                        "invoice_line_ids": [
                            (
                                0,
                                0,
                                {
                                    "name": line.name,
                                    "price_unit": price_unit,
                                    "tax_ids": [(6, 0, tax.ids)],
                                    "account_id": line.expense_account_id.id,
                                },
                            )
                        ],
                    }
                )
                with self.assertRaisesRegex(UserError, "does not match the gross amount"):
                    line._sync_receipt_rounding(voucher)

    def test_gross_amount_rounding_still_closes_542(self):
        """Un brut care nu se împarte exact (100 lei cu TVA 21% pe deasupra) dă un total al
        decontului identic cu al chitanței, deci 542 se închide la zero."""
        deduction = self._new_deduction(100.0)
        self._new_line(deduction, 100.0, self.tax_21)
        voucher_total = deduction.amount_vouchers
        deduction.validate_expenses()
        self.assertAlmostEqual(deduction.voucher_ids.amount_total, voucher_total, places=2)
        lines_542 = self._lines_for_expenses(deduction).filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("debit")), sum(lines_542.mapped("credit")), places=2)

    def test_difference_note_dated_on_settlement(self):
        """Nota de regularizare a diferenței (casă ↔ 542) poartă data decontului, nu data avansului."""
        advance_date = fields.Date.subtract(fields.Date.today(), days=5)
        deduction = self._new_deduction(500.0, date_advance=advance_date, date_expense=fields.Date.today())
        self._new_line(deduction, 300.0)
        deduction.validate_expenses()
        diff_moves = self._lines_for_expenses(deduction).filtered(lambda l: l.account_id == self.acc_cash).move_id
        advance_move = diff_moves.filtered(lambda m: m.date == advance_date)
        refund_move = diff_moves - advance_move
        self.assertEqual(len(refund_move), 1)
        self.assertEqual(refund_move.date, fields.Date.today())
        self.assertAlmostEqual(refund_move.line_ids.filtered(lambda l: l.account_id == self.acc_cash).debit, 200.0)

    def test_supplier_payment_without_bill_is_supplier_advance(self):
        """Plata directă către un furnizor fără datorii deschise e un avans acordat furnizorului:
        Dr 4092 = Cr 401, reconciliat cu Dr 401 = Cr 542 — pe 401 nu rămâne sold debitor."""
        acc_4092 = self.env["account.account"].create(
            {"name": "Furnizori-debitori servicii", "code": "4092TEST", "account_type": "asset_current"}
        )
        deduction = self._new_deduction(100.0)
        self._new_line(deduction, 100.0, type="supplier_payment")
        deduction.validate_expenses()
        lines = self._lines_for_expenses(deduction)
        payable = lines.filtered(lambda l: l.account_id == self.acc_payable)
        self.assertAlmostEqual(sum(payable.mapped("balance")), 0.0, places=2)
        self.assertTrue(all(payable.mapped("reconciled")))
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.account_id == acc_4092).mapped("debit")), 100.0)
        lines_542 = lines.filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("debit")), sum(lines_542.mapped("credit")), places=2)

    # Decont în valută: casa în valută, fiecare notă la cursul din data ei, diferența de curs pe 665/765

    def _foreign_cash_journal(self, currency):
        account = self.env["account.account"].create(
            {"name": "Casa în valută", "code": "5314TEST", "account_type": "asset_cash", "currency_id": currency.id}
        )
        return self.env["account.journal"].create(
            {
                "name": "Casa valută",
                "code": "CSHV",
                "type": "cash",
                "currency_id": currency.id,
                "default_account_id": account.id,
                "company_id": self.company.id,
            }
        )

    def _set_rate(self, currency, date, company_per_unit):
        """Odoo aplică la data D cursul cu data strict anterioară (cursul BNR publicat în ziua
        precedentă), iar înaintea primului curs, cel mai vechi; deci un curs pentru operațiunile
        din `date` se înregistrează cu o zi înainte."""
        date = fields.Date.subtract(date, days=1)
        vals = {"currency_id": currency.id, "name": date, "company_id": self.company.id}
        rate = self.env["res.currency.rate"].search([(key, "=", value) for key, value in vals.items()])
        if rate:
            rate.rate = 1 / company_per_unit
        else:
            self.env["res.currency.rate"].create(dict(vals, rate=1 / company_per_unit))
        # inverse_rate e calculat nestocat, ținut în cache per context (dată)
        self.env.invalidate_all()

    def test_foreign_currency_deduction_follows_cash_journal(self):
        """Decontul pe o casă în valută e în moneda casei; liniile o preiau, iar avansul e notat
        în valută și în lei la cursul din data avansului."""
        foreign = self._foreign_currency(self.company)
        journal = self._foreign_cash_journal(foreign)
        deduction = self._new_deduction(100.0, journal_id=journal.id)
        self.assertEqual(deduction.currency_id, foreign)
        self.assertTrue(deduction.is_foreign_currency)
        line = self._new_line(deduction, 50.0)
        self.assertEqual(line.currency_id, foreign)
        advance_lines = self._lines_for_expenses(deduction)
        cash_line = advance_lines.filtered(lambda l: l.account_id == journal.default_account_id)
        self.assertEqual(cash_line.currency_id, foreign)
        self.assertAlmostEqual(cash_line.amount_currency, -100.0, places=2)
        self.assertAlmostEqual(cash_line.credit, 500.0, places=2)  # curs 5 lei / unitate

    def test_foreign_currency_exchange_difference_closes_542(self):
        """Avans 100 la 5,00, cheltuială 121 la 5,10, plată suplimentară 21 la 5,10: 542 e zero în
        valută, diferența de curs (100 × 5,00 − 100 × 5,10 = −10 lei) se închide pe 765."""
        foreign = self._foreign_currency(self.company)
        journal = self._foreign_cash_journal(foreign)
        acc_765 = self.env["account.account"].create(
            {"name": "Venituri diferențe curs", "code": "765TEST", "account_type": "income_other"}
        )
        acc_665 = self.env["account.account"].create(
            {"name": "Cheltuieli diferențe curs", "code": "665TEST", "account_type": "expense"}
        )
        self.company.write(
            {"income_currency_exchange_account_id": acc_765.id, "expense_currency_exchange_account_id": acc_665.id}
        )
        advance_date = fields.Date.subtract(fields.Date.today(), days=5)
        self._set_rate(foreign, advance_date, 5.0)
        self._set_rate(foreign, fields.Date.today(), 5.1)
        deduction = self._new_deduction(
            100.0, journal_id=journal.id, date_advance=advance_date, date_expense=fields.Date.today()
        )
        self._new_line(deduction, 121.0, self.tax_21, date=fields.Date.today())
        deduction.validate_expenses()

        voucher = deduction.voucher_ids
        self.assertEqual(voucher.currency_id, foreign)
        self.assertAlmostEqual(voucher.amount_total, 121.0, places=2)
        self.assertAlmostEqual(voucher.amount_total_signed, -617.1, places=2)
        self.assertEqual(voucher.payment_state, "paid")

        lines = self._lines_for_expenses(deduction)
        lines_542 = lines.filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("amount_currency")), 0.0, places=2)
        self.assertAlmostEqual(sum(lines_542.mapped("balance")), 0.0, places=2)
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.account_id == acc_765).mapped("credit")), 10.0)
        extra = lines.filtered(lambda l: l.account_id == journal.default_account_id and l.date == fields.Date.today())
        self.assertAlmostEqual(extra.amount_currency, -21.0, places=2)
        self.assertAlmostEqual(extra.credit, 107.1, places=2)

        deduction.invalidate_expenses()
        self.assertFalse(self._lines_for_expenses(deduction))

    def test_foreign_currency_diem_closes_542(self):
        """Diurna în valută se înregistrează la cursul din data decontului, iar 542 se închide."""
        foreign = self._foreign_currency(self.company)
        journal = self._foreign_cash_journal(foreign)
        acc_665 = self.env["account.account"].create(
            {"name": "Cheltuieli diferențe curs", "code": "665TEST", "account_type": "expense"}
        )
        acc_765 = self.env["account.account"].create(
            {"name": "Venituri diferențe curs", "code": "765TEST", "account_type": "income_other"}
        )
        self.company.write(
            {"income_currency_exchange_account_id": acc_765.id, "expense_currency_exchange_account_id": acc_665.id}
        )
        advance_date = fields.Date.subtract(fields.Date.today(), days=3)
        self._set_rate(foreign, advance_date, 5.0)
        self._set_rate(foreign, fields.Date.today(), 4.9)
        deduction = self._new_deduction(
            175.0,
            journal_id=journal.id,
            date_advance=advance_date,
            date_expense=fields.Date.today(),
            diem=87.5,
            days=2,
        )
        deduction.validate_expenses()
        diem_line = deduction.move_id.line_ids.filtered(lambda l: l.account_id == self.acc_exp)
        self.assertAlmostEqual(diem_line.amount_currency, 175.0, places=2)
        self.assertAlmostEqual(diem_line.debit, 857.5, places=2)
        lines_542 = (self._lines_for_expenses(deduction) | deduction.move_id.line_ids).filtered(
            lambda l: l.account_id == self.acc_542
        )
        self.assertAlmostEqual(sum(lines_542.mapped("balance")), 0.0, places=2)
        # avans 875 lei, diurnă 857,50 lei: diferență nefavorabilă 17,50 lei pe 665
        self.assertAlmostEqual(
            sum(self._lines_for_expenses(deduction).filtered(lambda l: l.account_id == acc_665).mapped("debit")), 17.5
        )

    # Decont prin bancă: virament pe cardul personal (542 prin 5125) și card de firmă (fără 542)

    def _bank_journal(self, code="BNKT", outstanding=True):
        journal = self.env["account.journal"].create(
            {"name": f"Banca {code}", "code": code, "type": "bank", "company_id": self.company.id}
        )
        if outstanding:
            account = self.env["account.account"].create(
                {
                    "name": f"Sume în curs de decontare {code}",
                    "code": f"5125{code}",
                    "account_type": "asset_current",
                    "reconcile": True,
                }
            )
            method_lines = journal.inbound_payment_method_line_ids | journal.outbound_payment_method_line_ids
            method_lines.payment_account_id = account
        return journal

    def test_transfer_advance_and_refund_through_outstanding_account(self):
        """Avans virat pe cardul personal: Dr 542 = Cr 5125 (plăți în curs, reconciliat apoi cu extrasul),
        restituirea Dr 5125 = Cr 542; nimic direct pe contul băncii, deci fără dublare la extras."""
        bank = self._bank_journal()
        outstanding = bank.outbound_payment_method_line_ids.payment_account_id
        deduction = self._new_deduction(1000.0, settlement_mode="transfer", journal_id=bank.id)
        advance_lines = self._lines_for_expenses(deduction)
        self.assertAlmostEqual(
            sum(advance_lines.filtered(lambda l: l.account_id == outstanding).mapped("credit")), 1000.0
        )
        self.assertEqual(
            advance_lines.filtered(lambda l: l.account_id == outstanding).partner_id, self.employee_partner
        )
        self._new_line(deduction, 800.0)
        deduction.validate_expenses()
        lines = self._lines_for_expenses(deduction)
        self.assertFalse(lines.filtered(lambda l: l.account_id == bank.default_account_id))
        refund = lines.filtered(lambda l: l.account_id == outstanding and l.debit)
        self.assertAlmostEqual(refund.debit, 200.0, places=2)
        lines_542 = lines.filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(sum(lines_542.mapped("balance")), 0.0, places=2)
        self.assertEqual(deduction.voucher_ids.payment_state, "paid")

    def test_transfer_requires_outstanding_account(self):
        """Fără cont de plăți în curs pe jurnalul de bancă, avansul nu se poate posta (ar ajunge direct
        pe 5121 și s-ar dubla cu extrasul)."""
        bank = self._bank_journal("BNKN", outstanding=False)
        deduction = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(500.0), settlement_mode="transfer", journal_id=bank.id)
        )
        with self.assertRaises(UserError):
            deduction.validate_advance()

    def test_transfer_requires_bank_journal(self):
        deduction = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(500.0), settlement_mode="transfer")
        )
        # înainte de avans numărul e „/”: mesajul numește decontul după angajat
        with self.assertRaisesRegex(UserError, self.employee.name):
            deduction.validate_advance()

    def test_company_card_receipts_settled_on_card_without_542(self):
        """Card de firmă: chitanța Dr 6xx/4426 = Cr 401, decontată Dr 401 = Cr 5125 al cardului
        (partenerul furnizor), fără 542; diurna Dr 625 = Cr 542 se plătește angajatului din casă."""
        card = self._bank_journal("CARD")
        card_outstanding = card.outbound_payment_method_line_ids.payment_account_id
        deduction = self._new_deduction(0.0, settlement_mode="company_card", card_journal_id=card.id, diem=42.5, days=2)
        self.assertFalse(self._lines_for_expenses(deduction))
        self._new_line(deduction, 121.0, self.tax_21)
        self.assertAlmostEqual(deduction.difference, 85.0, places=2)  # doar diurna se datorează angajatului
        deduction.validate_expenses()
        self.assertEqual(deduction.state, "done")
        voucher = deduction.voucher_ids
        self.assertAlmostEqual(voucher.amount_total, 121.0, places=2)
        self.assertEqual(voucher.payment_state, "paid")
        lines = self._lines_for_expenses(deduction)
        card_line = lines.filtered(lambda l: l.account_id == card_outstanding)
        self.assertAlmostEqual(card_line.credit, 121.0, places=2)
        self.assertEqual(card_line.partner_id, self.supplier)
        self.assertEqual(card_line.journal_id, card)
        lines_542 = (lines | deduction.move_id.line_ids).filtered(lambda l: l.account_id == self.acc_542)
        # 542: Cr 85 diurnă, Dr 85 plata diurnei din casă — nicio sumă de pe chitanță
        self.assertAlmostEqual(sum(lines_542.mapped("credit")), 85.0, places=2)
        self.assertAlmostEqual(sum(lines_542.mapped("balance")), 0.0, places=2)
        cash_paid = lines.filtered(lambda l: l.account_id == self.acc_cash)
        self.assertAlmostEqual(cash_paid.credit, 85.0, places=2)

        deduction.invalidate_expenses()
        self.assertFalse(self._lines_for_expenses(deduction))

    def test_company_card_supplier_payment_settled_on_card(self):
        """Plată directă cu cardul firmei către un furnizor: Dr 401 = Cr 5125 al cardului, reconciliat
        cu factura deschisă a furnizorului."""
        card = self._bank_journal("CRD2")
        card_outstanding = card.outbound_payment_method_line_ids.payment_account_id
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.supplier.id,
                "invoice_date": fields.Date.today(),
                "journal_id": self.purchase_journal.id,
                "invoice_line_ids": [(0, 0, {"name": "Servicii", "price_unit": 300.0, "account_id": self.acc_exp.id})],
            }
        )
        bill.action_post()
        deduction = self._new_deduction(0.0, settlement_mode="company_card", card_journal_id=card.id)
        self._new_line(deduction, 300.0, type="supplier_payment")
        deduction.validate_expenses()
        self.assertEqual(bill.payment_state, "paid")
        lines = self._lines_for_expenses(deduction)
        self.assertAlmostEqual(sum(lines.filtered(lambda l: l.account_id == card_outstanding).mapped("credit")), 300.0)
        self.assertFalse(lines.filtered(lambda l: l.account_id == self.acc_542))

    def test_company_card_rejects_advance_and_missing_journal(self):
        """Cu cardul firmei nu există avans, iar jurnalul cardului e obligatoriu."""
        card = self._bank_journal("CRD3")
        with_advance = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(100.0), settlement_mode="company_card", card_journal_id=card.id)
        )
        with self.assertRaises(UserError):
            with_advance.validate_advance()
        without_journal = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(0.0), settlement_mode="company_card")
        )
        with self.assertRaises(UserError):
            without_journal.validate_advance()
        # un jurnal de casă ca „jurnal al cardului” (import / API) ar posta pe casă în loc de 5125
        cash_as_card = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(0.0), settlement_mode="company_card", card_journal_id=self.cash_journal.id)
        )
        with self.assertRaises(UserError):
            cash_as_card.validate_advance()

    def test_employee_readable_by_invoicing_user_without_hr(self):
        """Un utilizator cu Facturare dar fără drept HR (ex. casierul POS) citește angajatul prin
        hr.employee.public: jurnalul cardului nu trebuie să intre în prefetch (AccessError)."""
        self.employee.expenses_card_journal_id = self._bank_journal("CRD5")
        user = self._expenses_user("expenses_invoice_no_hr", ["base.group_user", "account.group_account_invoice"])
        self.assertFalse(user.has_group("hr.group_hr_user"))
        employee = self.employee.with_user(user)
        employee.invalidate_recordset()
        self.assertEqual(employee.name, self.employee.name)

    def test_company_card_journal_proposed_for_expenses_only_user(self):
        """Jurnalul cardului de pe angajat (vizibil doar grupului HR) e propus pe decont și pentru
        un utilizator cu rolul de cheltuieli fără acel grup (aici cu acces de citire la contabilitate,
        necesar oricum pentru jurnalele decontului), fără AccessError."""
        card = self._bank_journal("CRD4")
        self.employee.expenses_card_journal_id = card
        user = self._expenses_user(
            "expenses_card_only_user", ["deltatech_expenses.group_expenses_user", "account.group_account_readonly"]
        )
        self.assertFalse(user.has_group("account.group_account_invoice"))
        deduction = (
            self.env["deltatech.expenses.deduction"]
            .with_user(user)
            .new({"employee_id": self.employee.id, "settlement_mode": "company_card"})
        )
        deduction._onchange_employee_card()
        self.assertEqual(deduction.card_journal_id, card)
        deduction.card_journal_id = False
        deduction._onchange_settlement_mode()
        self.assertEqual(deduction.card_journal_id, card)
        # decont în altă companie decât cea a cardului: jurnalul nu e propus
        company_b = self.env["res.company"].create({"name": "Expenses card proposal company B"})
        deduction.company_id = company_b
        deduction._onchange_employee_card()
        self.assertFalse(deduction.card_journal_id)
        deduction.company_id = self.company
        # alt angajat, fără card: jurnalul cardului precedent nu rămâne pe decont
        deduction.employee_id = self.env["hr.employee"].create({"name": "Fără card"})
        deduction._onchange_employee_card()
        self.assertFalse(deduction.card_journal_id)

    def test_employee_without_accounting_group_can_create_and_open_deduction(self):
        """#3811: rolul Angajat, fără niciun grup contabil, creează și deschide un decont: jurnalul de
        casă implicit și onchange-ul modului de decontare nu cer drept de citire pe account.journal,
        iar formularul nu îi expune jurnalele."""
        user = self._expenses_user("expenses_3811_employee", ["deltatech_expenses.group_expenses_user"])
        self.employee.user_id = user
        self.assertFalse(user.has_group("account.group_account_readonly"))
        self.assertFalse(user.has_group("account.group_account_invoice"))
        self.env["account.journal"].invalidate_model()
        with self.assertRaises(AccessError):
            self.env["account.journal"].with_user(user).search([])
        deduction_model = self.env["deltatech.expenses.deduction"].with_user(user).with_company(self.company)
        # valorile implicite (jurnal de casă, jurnal de diurnă) se completează fără AccessError
        deduction = deduction_model.new({"employee_id": self.employee.id})
        self.assertEqual(deduction.journal_id.sudo().type, "cash")
        self.assertTrue(deduction.currency_id)
        # onchange-ul modului de decontare
        deduction.settlement_mode = "transfer"
        deduction._onchange_settlement_mode()
        self.assertEqual(deduction.journal_id.sudo().type, "bank")
        deduction.settlement_mode = "cash"
        deduction._onchange_settlement_mode()
        self.assertEqual(deduction.journal_id.sudo().type, "cash")
        # crearea și citirea decontului
        record = deduction_model.create({"employee_id": self.employee.id})
        record.invalidate_recordset()
        self.assertEqual(record.employee_id, self.employee)
        self.assertEqual(record.currency_id, self.company.currency_id)
        self.assertTrue(record.read(["journal_id", "currency_id"]))
        # formularul nu expune jurnalele celui fără drepturi contabile
        arch = deduction_model.get_view(view_type="form")["arch"]
        for name in ("journal_id", "card_journal_id", "expense_journal_id", "journal_diem_id"):
            self.assertNotIn(f'name="{name}"', arch)
        # contabilul le vede
        arch_acc = (
            self.env["deltatech.expenses.deduction"]
            .with_user(self.env.ref("base.user_admin"))
            .get_view(view_type="form")["arch"]
        )
        self.assertIn('name="journal_id"', arch_acc)

    def test_company_card_journal_of_another_company_rejected(self):
        """Jurnalul cardului trebuie să fie al companiei decontului (check_company), și prin RPC."""
        company_b = self.env["res.company"].create({"name": "Expenses card company B"})
        self.env.user.company_ids |= company_b
        card_b = (
            self.env["account.journal"]
            .with_company(company_b)
            .create({"name": "Card B", "code": "CRDB", "type": "bank", "company_id": company_b.id})
        )
        with self.assertRaises(UserError):
            self.env["deltatech.expenses.deduction"].create(
                dict(self._deduction_vals(0.0), settlement_mode="company_card", card_journal_id=card_b.id)
            )
        # nici pe angajat (al companiei principale) nu se poate seta cardul altei companii
        with self.assertRaises(UserError):
            self.employee.expenses_card_journal_id = card_b

    def test_company_card_currency_follows_card_journal(self):
        """Pe cardul firmei moneda decontului vine din jurnalul cardului; un jurnal în altă monedă
        decât decontul e refuzat la avans."""
        foreign = self._foreign_currency(self.company)
        card = self._bank_journal("CRDV")
        card.currency_id = foreign
        deduction = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(0.0), settlement_mode="company_card", card_journal_id=card.id)
        )
        self.assertEqual(deduction.currency_id, foreign)
        deduction.currency_id = self.company.currency_id
        with self.assertRaises(UserError):
            deduction.validate_advance()

    def test_company_card_per_diem_journal_currency(self):
        """Cu cardul firmei (în lei), diurna se plătește din jurnalul de plată: unul în valută e refuzat cu
        un mesaj despre plata diurnei, nu se postează note în moneda greșită."""
        foreign = self._foreign_currency(self.company)
        card = self._bank_journal("CRDL")
        cash_foreign = self._foreign_cash_journal(foreign)
        deduction = self.env["deltatech.expenses.deduction"].create(
            dict(
                self._deduction_vals(0.0),
                settlement_mode="company_card",
                card_journal_id=card.id,
                journal_id=cash_foreign.id,
            )
        )
        self.assertEqual(deduction.currency_id, self.company.currency_id)
        with self.assertRaisesRegex(UserError, "per diem"):
            deduction.validate_advance()

    def test_card_journal_ignored_outside_company_card(self):
        """Pe numerar / virament jurnalul cardului (completat din angajat, invizibil) nu intră în
        verificarea de monedă: un card în valută nu blochează avansul unui decont în lei."""
        foreign = self._foreign_currency(self.company)
        card = self._bank_journal("CRDE")
        card.currency_id = foreign
        deduction = self.env["deltatech.expenses.deduction"].create(
            dict(self._deduction_vals(100.0), card_journal_id=card.id)
        )
        self.assertEqual(deduction.currency_id, self.company.currency_id)
        deduction.validate_advance()
        self.assertEqual(deduction.state, "advance")

    # --- decont fără note de plată (bifa account.journal.expenses_no_payment_moves) ---

    def _draft_deduction(self, **vals):
        values = {
            "employee_id": self.employee.id,
            "journal_id": self.cash_journal.id,
            "expense_journal_id": self.adv_journal.id,
            "journal_diem_id": self.diary_journal.id,
            "account_diem_id": self.acc_exp.id,
        }
        values.update(vals)
        return self.env["deltatech.expenses.deduction"].create(values)

    def _employee_542_lines(self):
        return self.env["account.move.line"].search(
            [
                ("account_id", "=", self.acc_542.id),
                ("partner_id", "=", self.employee_partner.id),
                ("parent_state", "=", "posted"),
            ]
        )

    def test_no_payment_moves_books_only_expenses_on_542(self):
        """Fără note de plată: decontul se validează din Ciornă și înregistrează doar cheltuielile
        (chitanță, plată furnizor, diurnă) pe 542 cu angajatul; nicio notă pe casă, nicio diferență."""
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction(days=1, diem=50.0)
        self.assertTrue(deduction.date_advance)
        self._new_line(deduction, 121.0, taxes=self.tax_21)
        self._new_line(deduction, 100.0, type="supplier_payment")
        deduction.validate_expenses()

        self.assertEqual(deduction.state, "done")
        self.assertNotEqual(deduction.number, "/")
        moves = self._lines_for_expenses(deduction).move_id | deduction.move_id
        self.assertFalse(moves.line_ids.filtered(lambda l: l.account_id == self.acc_cash))
        self.assertFalse(moves.filtered(lambda m: m.journal_id == self.cash_journal))
        lines_542 = self._employee_542_lines()
        self.assertAlmostEqual(sum(lines_542.mapped("credit")), 271.0)
        self.assertAlmostEqual(sum(lines_542.mapped("debit")), 0.0)
        deduction.invalidate_recordset(["employee_balance"])
        self.assertAlmostEqual(deduction.employee_balance, -271.0)

    def test_per_diem_line_books_625_on_542(self):
        """Linia de tip Diurnă: fără TVA, fără chitanță, Dr 625 = Cr 542 cu angajatul; se adaugă la
        diurna din antet într-o singură notă, iar chitanțele rămân separate."""
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction(days=1, diem=50.0)
        self._new_line(deduction, 121.0, taxes=self.tax_21)
        diem_line = self._new_line(deduction, 85.0, type="per_diem", taxes=self.tax_21)
        self.assertEqual(diem_line.expense_account_id, self.acc_exp)
        self.assertFalse(diem_line.tax_amount)
        self.assertAlmostEqual(diem_line.price_subtotal, 85.0)
        self.assertAlmostEqual(deduction.total_diem, 135.0)
        self.assertAlmostEqual(deduction.amount_vouchers, 121.0)
        deduction.validate_expenses()

        self.assertEqual(deduction.state, "done")
        diem_move = deduction.move_id
        self.assertEqual(len(diem_move.line_ids), 3)
        self.assertAlmostEqual(
            sum(diem_move.line_ids.filtered(lambda l: l.account_id == self.acc_542).mapped("credit")), 135.0
        )
        self.assertAlmostEqual(
            sum(diem_move.line_ids.filtered(lambda l: l.account_id == self.acc_exp).mapped("debit")), 135.0
        )
        self.assertFalse(
            self.env["account.move"]
            .search([("expenses_deduction_id", "=", deduction.id), ("move_type", "=", "in_receipt")])
            .filtered(lambda m: m.amount_total == 85.0)
        )
        lines_542 = self._employee_542_lines()
        self.assertAlmostEqual(sum(lines_542.mapped("credit")), 256.0)

    def test_per_diem_header_follows_total_diem(self):
        """Diurna din antet din notă e cea din „Total diurnă”: un modul care scoate o parte din decont
        (partea impozabilă plătită prin salarii) o scade din `total_diem`, iar nota 625 = 542 rămâne
        echilibrată pe suma redusă."""
        model = type(self.env["deltatech.expenses.deduction"])
        compute = model._compute_amount

        def reduced(records):
            result = compute(records)
            for rec in records:
                rec.total_diem -= 20.0
            return result

        self.cash_journal.expenses_no_payment_moves = True
        with patch.object(model, "_compute_amount", reduced):
            deduction = self._draft_deduction(days=2, diem=50.0)
            self._new_line(deduction, 85.0, type="per_diem")
            deduction.invalidate_recordset(["total_diem"])
            self.assertAlmostEqual(deduction.total_diem, 165.0)
            deduction.validate_expenses()

        diem_move = deduction.move_id
        self.assertEqual(diem_move.state, "posted")
        self.assertAlmostEqual(
            sum(diem_move.line_ids.filtered(lambda l: l.account_id == self.acc_542).mapped("credit")), 165.0
        )
        self.assertAlmostEqual(sum(diem_move.line_ids.filtered(lambda l: l.name == "Diurnă").mapped("debit")), 80.0)

    def test_per_diem_line_foreign_currency_balanced_at_expense_rate(self):
        """Decont în valută: diurna din antet și linia de diurnă sunt la cursul din data decontului, iar
        creditul 542 este egal cu suma debitelor, deci nota e echilibrată la un curs diferit de 1."""
        foreign = self._foreign_currency(self.company)
        journal = self._foreign_cash_journal(foreign)
        acc_665 = self.env["account.account"].create(
            {"name": "Cheltuieli diferențe curs", "code": "665TPD", "account_type": "expense"}
        )
        acc_765 = self.env["account.account"].create(
            {"name": "Venituri diferențe curs", "code": "765TPD", "account_type": "income_other"}
        )
        self.company.write(
            {"income_currency_exchange_account_id": acc_765.id, "expense_currency_exchange_account_id": acc_665.id}
        )
        advance_date = fields.Date.subtract(fields.Date.today(), days=3)
        self._set_rate(foreign, advance_date, 5.0)
        self._set_rate(foreign, fields.Date.today(), 4.9)
        deduction = self._new_deduction(
            175.0,
            journal_id=journal.id,
            date_advance=advance_date,
            date_expense=fields.Date.today(),
            diem=87.5,
            days=1,
        )
        self._new_line(deduction, 87.5, type="per_diem")
        self.assertAlmostEqual(deduction.total_diem, 175.0, places=2)
        deduction.validate_expenses()
        diem_move = deduction.move_id
        debits = diem_move.line_ids.filtered(lambda l: l.account_id == self.acc_exp)
        self.assertEqual(len(debits), 2)
        self.assertAlmostEqual(sum(debits.mapped("amount_currency")), 175.0, places=2)
        self.assertAlmostEqual(sum(debits.mapped("debit")), 857.5, places=2)
        credit_542 = diem_move.line_ids.filtered(lambda l: l.account_id == self.acc_542)
        self.assertAlmostEqual(credit_542.amount_currency, -175.0, places=2)
        self.assertAlmostEqual(credit_542.credit, 857.5, places=2)

    def test_per_diem_line_company_card_is_owed_to_employee(self):
        """Card de firmă: linia de diurnă intră în suma datorată angajatului (diferența) și se
        contabilizează Dr 625 = Cr 542, plătită din jurnalul de plată."""
        card = self._bank_journal("CPDL")
        deduction = self._new_deduction(0.0, settlement_mode="company_card", card_journal_id=card.id)
        self._new_line(deduction, 85.0, type="per_diem")
        self.assertAlmostEqual(deduction.amount_vouchers, 0.0, places=2)
        self.assertAlmostEqual(deduction.difference, 85.0, places=2)
        deduction.validate_expenses()
        self.assertEqual(deduction.state, "done")
        diem_move = deduction.move_id
        self.assertAlmostEqual(
            sum(diem_move.line_ids.filtered(lambda l: l.account_id == self.acc_exp).mapped("debit")), 85.0
        )
        lines_542 = (self._lines_for_expenses(deduction) | diem_move.line_ids).filtered(
            lambda l: l.account_id == self.acc_542
        )
        self.assertAlmostEqual(sum(lines_542.mapped("credit")), 85.0, places=2)
        self.assertAlmostEqual(sum(lines_542.mapped("balance")), 0.0, places=2)

    def test_per_diem_line_without_account_is_refused(self):
        """Linia de diurnă cu contul golit manual e refuzată la validare, cu un mesaj despre cont."""
        deduction = self._new_deduction(0.0)
        diem_line = self._new_line(deduction, 85.0, type="per_diem")
        diem_line.expense_account_id = False
        with self.assertRaisesRegex(UserError, "per diem line"):
            deduction.validate_expenses()

    def test_no_payment_moves_cash_withdrawal_reconciled_on_542(self):
        """Banii ridicați de angajat se înregistrează din casă / extras (Dr 542 = Cr 5311, partener angajatul)
        și se reconciliază standard pe 542 cu cheltuielile decontului; soldul rămas e pe angajat."""
        self.acc_542.reconcile = True  # condiție de configurare a variantei (fișa, pasul 11)
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction()
        self._new_line(deduction, 121.0, taxes=self.tax_21)
        self._new_line(deduction, 150.0)
        deduction.validate_expenses()
        withdrawal = self.env["account.move"].create(
            {
                "journal_id": self.cash_journal.id,
                "date": fields.Date.today(),
                "line_ids": [
                    (0, 0, {"account_id": self.acc_542.id, "partner_id": self.employee_partner.id, "debit": 300.0}),
                    (0, 0, {"account_id": self.acc_cash.id, "partner_id": self.employee_partner.id, "credit": 300.0}),
                ],
            }
        )
        withdrawal.action_post()
        lines_542 = self._employee_542_lines()
        lines_542.reconcile()
        self.assertTrue(all(lines_542.filtered("credit").mapped("reconciled")))
        self.assertAlmostEqual(sum(lines_542.mapped("amount_residual")), 29.0)
        deduction.invalidate_recordset(["employee_balance"])
        self.assertAlmostEqual(deduction.employee_balance, 29.0)

    def _expense_journal_542_in(self, currency):
        account = self.env["account.account"].create(
            {
                "name": "Avansuri trezorerie valută",
                "code": "542EUR",
                "account_type": "asset_current",
                "currency_id": currency.id,
                "reconcile": True,
            }
        )
        return self.env["account.journal"].create(
            {
                "name": "Avansuri valută",
                "code": "ADJV",
                "type": "general",
                "default_account_id": account.id,
                "company_id": self.company.id,
            }
        )

    def test_no_payment_moves_foreign_currency_on_542_in_currency(self):
        """Fără note de plată, un decont în valută se validează doar pe un 542 analitic în valuta lui
        (valuta setată pe cont), ca soldul angajatului să intre în reevaluarea lunară; jurnalul se propune
        la schimbarea valutei."""
        self.cash_journal.expenses_no_payment_moves = True
        foreign = self._foreign_currency(self.company)
        deduction = self._draft_deduction(currency_id=foreign.id)
        self._new_line(deduction, 50.0)
        with self.assertRaises(UserError):
            deduction.validate_expenses()

        journal = self._expense_journal_542_in(foreign)
        deduction._onchange_currency_expense_journal()
        self.assertEqual(deduction.expense_journal_id, journal)
        deduction.validate_expenses()
        lines = self.env["account.move.line"].search(
            [("account_id", "=", journal.default_account_id.id), ("partner_id", "=", self.employee_partner.id)]
        )
        self.assertAlmostEqual(sum(lines.mapped("amount_currency")), -50.0)
        self.assertEqual(lines.currency_id, foreign)

    def test_no_payment_moves_company_currency_not_on_foreign_542(self):
        """Un decont în lei nu se validează pe 542 în valută; revenind la lei se propune 542 fără valută."""
        self.cash_journal.expenses_no_payment_moves = True
        foreign = self._foreign_currency(self.company)
        journal = self._expense_journal_542_in(foreign)
        deduction = self._draft_deduction(expense_journal_id=journal.id)
        self._new_line(deduction, 50.0)
        with self.assertRaises(UserError):
            deduction.validate_expenses()
        deduction._onchange_currency_expense_journal()
        self.assertEqual(deduction.expense_journal_id.default_account_id.code[:3], "542")
        self.assertFalse(deduction.expense_journal_id.default_account_id.currency_id)
        deduction.validate_expenses()
        self.assertEqual(deduction.state, "done")

    def test_no_payment_moves_company_card_on_542(self):
        """Cu bifa pe jurnalul cardului firmei cheltuiala trece pe 542 (angajatul), nu pe 5125: plata cu
        cardul din extras se reconciliază pe 542, ca o retragere de numerar."""
        card = self._bank_journal("CRDN")
        card.expenses_no_payment_moves = True
        deduction = self._draft_deduction(settlement_mode="company_card", card_journal_id=card.id)
        self.assertTrue(deduction.no_payment_moves)
        self._new_line(deduction, 50.0)
        deduction.validate_expenses()
        self.assertAlmostEqual(sum(self._employee_542_lines().mapped("credit")), 50.0)

    def test_no_payment_moves_rejects_advance(self):
        """Fără note de plată nu există pasul Avans, iar un avans completat pe decont e refuzat."""
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction()
        with self.assertRaises(UserError):
            deduction.validate_advance()
        deduction.advance = 100.0
        self._new_line(deduction, 50.0)
        with self.assertRaises(UserError):
            deduction.validate_expenses()

    def test_no_payment_moves_follows_journal_only_in_draft(self):
        """Varianta se ia din jurnalul decontului: un decont în Ciornă urmează bifa jurnalului, unul
        în starea Avans își păstrează fluxul clasic și se finalizează cu nota de diferență."""
        advanced = self._draft_deduction(advance=100.0, date_advance=fields.Date.today())
        advanced.validate_advance()
        draft = self._draft_deduction()
        self.assertFalse(draft.no_payment_moves)
        self.cash_journal.expenses_no_payment_moves = True
        self.assertTrue(draft.no_payment_moves)
        self.assertFalse(advanced.no_payment_moves)
        self._new_line(advanced, 100.0)
        advanced.validate_expenses()
        self.assertEqual(advanced.state, "done")
        self.cash_journal.expenses_no_payment_moves = False
        self.assertFalse(draft.no_payment_moves)

    def test_no_payment_moves_mixed_cash_classic_card_by_statement(self):
        """Același angajat: decontul pe casă (fără bifă) are avans și diferență și închide 542 pe decont;
        decontul pe cardul firmei (cu bifă) înregistrează doar cheltuielile pe 542, soldul rămâne pe angajat."""
        card = self._bank_journal("CRDM")
        card.expenses_no_payment_moves = True
        cash_report = self._draft_deduction(advance=200.0, date_advance=fields.Date.today())
        self.assertFalse(cash_report.no_payment_moves)
        cash_report.validate_advance()
        self._new_line(cash_report, 150.0)
        cash_report.validate_expenses()
        self.assertAlmostEqual(sum(self._employee_542_lines().mapped("balance")), 0.0)

        card_report = self._draft_deduction(settlement_mode="company_card", card_journal_id=card.id)
        self.assertTrue(card_report.no_payment_moves)
        self._new_line(card_report, 80.0)
        card_report.validate_expenses()
        self.assertEqual(card_report.state, "done")
        self.assertAlmostEqual(sum(self._employee_542_lines().mapped("balance")), -80.0)
        card_report.invalidate_recordset(["employee_balance"])
        self.assertAlmostEqual(card_report.employee_balance, -80.0)

    def test_employee_balance_action_opens_542_ledger(self):
        """Butonul de sold deschide fișa 542 a angajatului: notele postate, cu soldul cumulat."""
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction()
        self._new_line(deduction, 70.0)
        deduction.validate_expenses()
        action = deduction.action_view_employee_balance()
        self.assertEqual(action["res_model"], "account.move.line")
        lines = self.env["account.move.line"].search(action["domain"])
        self.assertEqual(lines, self._employee_542_lines())
        listed = self.env["account.move.line"].search_fetch(
            action["domain"], ["expenses_cumulated_balance"], order="date desc, move_name desc, id desc"
        )
        self.assertAlmostEqual(listed[0].expenses_cumulated_balance, -70.0)

    def test_employee_balance_in_currency_of_542(self):
        """Pe un 542 în valută soldul angajatului se arată în valuta contului."""
        self.cash_journal.expenses_no_payment_moves = True
        foreign = self._foreign_currency(self.company)
        journal = self._expense_journal_542_in(foreign)
        deduction = self._draft_deduction(currency_id=foreign.id, expense_journal_id=journal.id)
        self._new_line(deduction, 40.0)
        deduction.validate_expenses()
        deduction.invalidate_recordset(["employee_balance", "employee_balance_currency_id"])
        self.assertEqual(deduction.employee_balance_currency_id, foreign)
        self.assertAlmostEqual(deduction.employee_balance, -40.0)

    def test_no_payment_moves_invalidate_and_validate_again(self):
        """Invalidarea șterge notele decontului și îl readuce în Ciornă, de unde se validează din nou."""
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction()
        self._new_line(deduction, 80.0)
        deduction.validate_expenses()
        number = deduction.number
        deduction.invalidate_expenses()
        self.assertEqual(deduction.state, "draft")
        self.assertFalse(self._employee_542_lines())
        deduction.validate_expenses()
        self.assertEqual(deduction.number, number)
        self.assertAlmostEqual(sum(self._employee_542_lines().mapped("credit")), 80.0)

    def test_no_payment_moves_balance_readable_without_accounting_rights(self):
        """Soldul 542 al angajatului se citește și de aprobator, fără drept pe notele contabile."""
        self.cash_journal.expenses_no_payment_moves = True
        deduction = self._draft_deduction()
        self._new_line(deduction, 60.0)
        deduction.validate_expenses()
        approver = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Aprobator fără contabilitate",
                    "login": "expenses_balance_approver_test",
                    "group_ids": [(6, 0, [self.env.ref("deltatech_expenses.group_expenses_approver").id])],
                }
            )
        )
        self.assertFalse(approver.has_group("account.group_account_readonly"))
        deduction.invalidate_recordset(["employee_balance"])
        self.assertAlmostEqual(deduction.with_user(approver).employee_balance, -60.0)

    def test_migration_employee_per_deduction_company(self):
        """EXPENSES-003: migrarea mapează angajatul pe compania decontului."""
        import importlib.util
        from pathlib import Path

        company2 = self.env["res.company"].create({"name": "Second company"})
        partner = self.env["res.partner"].create({"name": "Shared Contact"})
        emp1 = self.env["hr.employee"].create(
            {"name": "Emp Co1", "work_contact_id": partner.id, "company_id": self.company.id}
        )
        vals = {
            "date_advance": fields.Date.today(),
            "employee_id": emp1.id,
            "journal_id": self.cash_journal.id,
            "expense_journal_id": self.adv_journal.id,
            "journal_diem_id": self.diary_journal.id,
            "account_diem_id": self.acc_exp.id,
        }
        ded1 = self.env["deltatech.expenses.deduction"].create(vals)
        ded2 = self.env["deltatech.expenses.deduction"].create(vals)
        self.env.cr.execute("ALTER TABLE deltatech_expenses_deduction ADD COLUMN x_old_partner_id integer")
        self.env.cr.execute(
            "UPDATE deltatech_expenses_deduction SET company_id = %s WHERE id = %s", (company2.id, ded2.id)
        )
        self.env.cr.execute(
            "UPDATE deltatech_expenses_deduction SET x_old_partner_id = %s WHERE id IN %s",
            (partner.id, tuple((ded1 | ded2).ids)),
        )
        path = Path(__file__).parent.parent / "migrations" / "19.0.3.0.0" / "post-migration.py"
        spec = importlib.util.spec_from_file_location("expenses_post_migration", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.migrate(self.env.cr, "19.0.2.0.0")

        (ded1 | ded2).invalidate_recordset()
        self.assertEqual(ded1.employee_id, emp1)
        self.assertNotEqual(ded2.employee_id, emp1)
        self.assertEqual(ded2.employee_id.company_id, company2)
        self.assertEqual(ded2.employee_id.work_contact_id, partner)

    # Avans în valută reevaluat la final de lună (l10n_ro_currency_revaluation, dacă e instalat):
    # implicit avans 100 la 5,00 (20.10), reevaluare la 31.10 la 5,20, decont în 10.11 la 5,30

    def _reval_setup(self, account_currency=True):
        if "l10n.ro.currency.revaluation" not in self.env:
            self.skipTest("l10n_ro_currency_revaluation is not installed")
        foreign = self._foreign_currency(self.company)
        account = self.env["account.account"]
        self.acc_765 = account.create({"name": "Ven. curs", "code": "765TEST", "account_type": "income_other"})
        self.acc_665 = account.create({"name": "Ch. curs", "code": "665TEST", "account_type": "expense"})
        journal_misc = self.env["account.journal"].create({"name": "Reval", "code": "RVL", "type": "general"})
        self.company.write(
            {
                "income_currency_exchange_account_id": self.acc_765.id,
                "expense_currency_exchange_account_id": self.acc_665.id,
                "account_revaluation_income_provision_account_id": self.acc_765.id,
                "account_revaluation_expense_provision_account_id": self.acc_665.id,
                "account_revaluation_journal_id": journal_misc.id,
                "l10n_ro_fx_revaluation_standard": "omfp_1802",
            }
        )
        # 542 ca în planul RO: asset_cash; analitic în valută dacă account_currency
        self.acc_542.write({"account_type": "asset_cash", "currency_id": account_currency and foreign.id})
        # cursul publicat în ultima zi bancară a lunii se aplică din ziua următoare
        for day, rate in (
            (date(2026, 9, 20), 5.1),
            (date(2026, 10, 20), 5.0),
            (date(2026, 11, 1), 5.2),
            (date(2026, 11, 10), 5.3),
            (date(2026, 12, 1), 5.4),
            (date(2026, 12, 10), 5.3),
        ):
            self._set_rate(foreign, day, rate)
        self.cash = self._foreign_cash_journal(foreign)
        # casa nu intră în scenariu (altfel reevaluarea ei amestecă 665 / 765)
        self.cash.default_account_id.exclude_provision_currency_ids = foreign

    def _reval_advance(self, day=date(2026, 10, 20), decont=date(2026, 11, 10)):
        return self._new_deduction(100.0, journal_id=self.cash.id, date_advance=day, date_expense=decont)

    def _reval_settle(self, deduction, amount=100.0, day=date(2026, 11, 10)):
        self._new_line(deduction, amount, date=day)
        deduction.validate_expenses()

    def _reval_scenario(self, account_currency=True):
        self._reval_setup(account_currency)
        deduction = self._reval_advance()
        self._reval_run(date(2026, 10, 31))
        self._reval_settle(deduction)
        return deduction

    def _reval_run(self, day):
        reval = self.env["l10n.ro.currency.revaluation"].create(
            {"date": day, "journal_id": self.company.account_revaluation_journal_id.id}
        )
        reval.action_compute()
        if reval.line_ids:
            reval.action_post()
            self.assertEqual(reval.move_id.state, "posted")
        return reval

    def _reval_assert(self, balance_542, loss, gain):
        """Soldul 542, pierderea netă pe 665 și câștigul net pe 765 din notele postate."""
        lines = self.env["account.move.line"].search([("parent_state", "=", "posted")])
        of = lambda account: lines.filtered(lambda line: line.account_id == account)  # noqa: E731
        result = (
            sum(of(self.acc_542).mapped("balance")),
            sum(of(self.acc_665).mapped("balance")),
            -sum(of(self.acc_765).mapped("balance")),
        )
        self.assertEqual(tuple(round(value, 2) for value in result), (balance_542, loss, gain))

    def test_reval_542_is_closed_by_the_deduction(self):
        self._reval_scenario()
        self._reval_assert(0.0, 0.0, 30.0)

    def test_reval_next_month_revaluation_after_deduction(self):
        self._reval_scenario()
        self._reval_run(date(2026, 11, 30))
        self._reval_assert(0.0, 0.0, 30.0)

    def test_reval_control_542_without_currency_is_not_revalued(self):
        self._reval_scenario(account_currency=False)
        self._reval_assert(0.0, 0.0, 30.0)

    def test_reval_only_the_last_revaluation_counts(self):
        self._reval_setup()
        deduction = self._reval_advance(decont=date(2026, 12, 10))
        self._reval_run(date(2026, 10, 31))
        self._reval_run(date(2026, 11, 30))
        self._reval_settle(deduction, day=date(2026, 12, 10))
        # reevaluat la 5,40 (540 lei), decontat la 5,30: pierdere de 10 lei
        self._reval_assert(0.0, 10.0, 40.0)

    def test_reval_receipt_dated_before_the_revaluation(self):
        """Bon din octombrie, introdus în decont după închiderea lunii: reevaluarea nu l-a văzut."""
        self._reval_setup()
        deduction = self._reval_advance()
        self._reval_run(date(2026, 10, 31))
        self._reval_settle(deduction, day=date(2026, 10, 25))
        self._reval_assert(0.0, 20.0, 20.0)

    def test_reval_cancelled_revaluation_is_ignored(self):
        self._reval_setup()
        deduction = self._reval_advance()
        self._reval_run(date(2026, 10, 31)).action_cancel()
        self._reval_settle(deduction)
        self._reval_assert(0.0, 0.0, 30.0)

    def test_reval_two_advances_on_the_same_account(self):
        self._reval_setup()
        first = self._reval_advance()
        second = self._reval_advance(day=date(2026, 9, 20))
        self._reval_run(date(2026, 10, 31))
        self._reval_settle(first)
        # al doilea avans (510 lei, reevaluat 520) rămâne deschis
        self._reval_assert(520.0, 0.0, 40.0)
        self._reval_settle(second)
        self._reval_assert(0.0, 0.0, 50.0)

    def test_reval_expense_below_advance_with_refund(self):
        self._reval_setup()
        deduction = self._reval_advance()
        self._reval_run(date(2026, 10, 31))
        self._reval_settle(deduction, amount=60.0)
        self._reval_assert(0.0, 0.0, 30.0)

    def test_reval_revalidation_after_invalidate(self):
        deduction = self._reval_scenario()
        deduction.invalidate_expenses()
        deduction.validate_advance()
        deduction.validate_expenses()
        self._reval_assert(0.0, 0.0, 30.0)

    def test_reval_decont_dated_on_the_revaluation_day(self):
        """Decont datat în luna închisă, validat după reevaluare: 542 se închide și atunci."""
        self._reval_setup()
        deduction = self._reval_advance(decont=date(2026, 10, 31))
        self._reval_run(date(2026, 10, 31))
        self._reval_settle(deduction, day=date(2026, 10, 25))
        self._reval_assert(0.0, 20.0, 20.0)
