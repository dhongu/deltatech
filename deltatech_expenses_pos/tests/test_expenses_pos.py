# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import base64

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

PDF = base64.b64encode(b"%PDF-1.4\n%%EOF\n").decode()


@tagged("post_install", "-at_install")
class TestExpensesPos(AccountTestInvoicingCommon):
    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        groups = "deltatech_expenses.group_expenses_accounting,point_of_sale.group_pos_manager"
        cls.env.user.write({"group_ids": [Command.link(cls.env.ref(group).id) for group in groups.split(",")]})
        cls.cashier = new_test_user(
            cls.env, "expense_cashier", groups="base.group_user,point_of_sale.group_pos_user", company_id=cls.company.id
        )
        cls.other_cashier = new_test_user(
            cls.env, "expense_other", groups="base.group_user,point_of_sale.group_pos_user", company_id=cls.company.id
        )
        cls.account_542 = cls._account("542")
        cls.account_taxi = cls._account("624")
        cls.account_material = cls._account("604")
        cls.advance_journal = cls.env["account.journal"].create(
            {"name": "Advances", "code": "AV542", "type": "general", "default_account_id": cls.account_542.id}
        )
        cls.cash_journal = cls.env["account.journal"].create({"name": "POS Cash", "code": "CPOS", "type": "cash"})
        cls.main_cash_journal = cls.env["account.journal"].create({"name": "Desk", "code": "DESK", "type": "cash"})
        cls.vat = cls.company_data["default_tax_purchase"]
        cls.taxi, cls.material = cls.env["deltatech.expenses.pos.category"].create(
            [
                {"name": "Taxi", "expense_account_id": cls.account_taxi.id, "tax_ids": [Command.set(cls.vat.ids)]},
                {
                    "name": "Materials",
                    "expense_account_id": cls.account_material.id,
                    "tax_ids": [Command.set(cls.vat.ids)],
                },
            ]
        )
        cls.employee = (
            cls.env["hr.employee"]
            .sudo()
            .create(
                {
                    "name": "Dan Moldovan",
                    "work_contact_id": cls.env["res.partner"].create({"name": "Dan Moldovan"}).id,
                }
            )
            .sudo(False)
        )
        cls.config = cls.env["pos.config"].create(
            {
                "name": "Shop",
                "payment_method_ids": [
                    Command.create({"name": "Cash Expense", "type": "cash", "journal_id": cls.cash_journal.id}),
                ],
                "expenses_cash_out": True,
                "expenses_cash_out_advance": True,
                "expenses_journal_id": cls.advance_journal.id,
                "expenses_document_required": False,
            }
        )
        cls.config.with_user(cls.cashier).open_ui()
        cls.session = cls.config.current_session_id
        cls.session.with_user(cls.cashier).set_opening_control(500, "")

    @classmethod
    def _account(cls, prefix):
        return cls.env["account.account"].search(
            [("code", "=like", f"{prefix}%"), ("company_ids", "in", cls.env.company.id)], limit=1
        )

    def _pay(self, amount, user=None, reason="Taxi to the bank", extra_employee=False, **expense):
        extras = {"expense": expense}
        if extra_employee:
            extras["employee_id"] = extra_employee.id
        lines = self.session.sudo().bank_statement_line_ids
        self.session.with_user(user or self.cashier).try_cash_in_out("out", amount, reason, False, **extras)
        self.session.invalidate_recordset(["bank_statement_line_ids"])
        return self.session.sudo().bank_statement_line_ids - lines

    def _deduction(self, line):
        return self.env["deltatech.expenses.deduction"].search([("pos_cash_line_id", "=", line.id)])

    def _balances(self, move):
        return {
            line.account_id.code[:3]: line.balance
            for line in move.line_ids
            if not line.currency_id.is_zero(line.balance)
        }

    # Expenses

    def test_service_is_posted_directly(self):
        line = self._pay(45, type="expense", category_id=self.taxi.id, document={"name": "taxi.pdf", "data": PDF})
        self.assertEqual(line.amount, -45)
        self.assertEqual(line.move_id.state, "posted")
        self.assertEqual(self._balances(line.move_id), {"531": -45, "624": 45})
        self.assertTrue(line.is_reconciled)
        self.assertFalse(self._deduction(line))
        document = self.env["ir.attachment"].search(
            [("res_model", "=", "account.move"), ("res_id", "=", line.move_id.id)]
        )
        self.assertEqual(document.mapped("name"), ["taxi.pdf"])
        self.assertEqual(self.session.bank_statement_id.balance_end, 455)

    def test_material_goes_through_an_expense_report(self):
        self.assertFalse(self.taxi.needs_deduction)
        self.assertTrue(self.material.needs_deduction)
        # repairs (611) do not have 531 as a direct counterpart
        self.taxi.expense_account_id = self._account("611")
        self.assertTrue(self.taxi.needs_deduction)
        with self.assertRaises(UserError):
            self._pay(100, type="expense", category_id=self.material.id)
        line = self._pay(
            100,
            type="expense",
            category_id=self.material.id,
            employee_id=self.employee.id,
            document={"name": "bon.pdf", "data": PDF},
        )
        self.assertEqual(self._balances(line.move_id), {"531": -100, "542": 100})
        deduction = self._deduction(line)
        self.assertEqual(deduction.state, "advance")
        self.assertTrue(deduction.pos_receipt)
        self.assertEqual(deduction.advance, 100)
        self.assertEqual(deduction.difference, 0)
        self.assertEqual(deduction.approved_by_id, self.cashier)
        self.assertEqual(deduction.expenses_line_ids.expense_account_id, self.account_material)
        self.assertFalse(deduction.expenses_line_ids.tax_ids)
        attachments = self.env["ir.attachment"].search([("name", "=", "bon.pdf")])
        self.assertEqual(set(attachments.mapped("res_model")), {"account.move", "deltatech.expenses.deduction"})
        # no second entry for the advance
        moves = self.env["account.move"].search([("expenses_deduction_id", "=", deduction.id)])
        self.assertFalse(moves)
        self.assertEqual(deduction.move_ids, line.move_id.line_ids)

    def test_receipt_with_vat_is_validated_by_the_accountant(self):
        line = self._pay(121, type="expense", category_id=self.taxi.id, with_vat=True, employee_id=self.employee.id)
        deduction = self._deduction(line)
        self.assertEqual(self._balances(line.move_id), {"531": -121, "542": 121})
        self.assertEqual(deduction.expenses_line_ids.tax_ids, self.vat)
        supplier = self.env["res.partner"].create({"name": "Taxi SRL"})
        deduction.expenses_line_ids.partner_id = supplier
        deduction.validate_expenses()
        self.assertEqual(deduction.state, "done")
        receipt = self.env["account.move"].search(
            [("expenses_deduction_id", "=", deduction.id), ("move_type", "=", "in_receipt")]
        )
        self.assertEqual(receipt.amount_total, 121)
        self.assertGreater(receipt.amount_tax, 0)
        self.assertEqual(receipt.payment_state, "paid")
        self.assertEqual(deduction.employee_balance, 0)

    # Advances

    def test_advance_creates_the_expense_report(self):
        line = self._pay(200, type="advance", employee_id=self.employee.id, reason="Tools")
        deduction = self._deduction(line)
        self.assertEqual(deduction.state, "advance")
        self.assertFalse(deduction.pos_receipt)
        self.assertFalse(deduction.expenses_line_ids)
        self.assertEqual(deduction.pos_session_name, self.session.name)
        self.assertEqual(line.partner_id, self.employee.work_contact_id)
        self.assertEqual(deduction.employee_balance, 200)
        # the first advance is not reported as given over itself
        self.assertFalse(deduction.message_ids.filtered(lambda message: "200" in (message.body or "")))

    def test_rest_of_the_advance_uses_the_settlement_journal(self):
        self.config.expenses_settlement_journal_id = self.main_cash_journal
        line = self._pay(200, type="advance", employee_id=self.employee.id, reason="Tools")
        deduction = self._deduction(line)
        deduction.expenses_line_ids = [
            Command.create({"name": "Tools", "amount": 180, "expense_account_id": self.account_material.id})
        ]
        deduction.validate_expenses()
        rest = self.env["account.move"].search(
            [("expenses_deduction_id", "=", deduction.id), ("journal_id", "=", self.main_cash_journal.id)]
        )
        self.assertEqual(self._balances(rest), {"531": 20, "542": -20})
        self.assertEqual(deduction.employee_balance, 0)

    def test_advance_over_an_unjustified_one(self):
        self.company.expenses_unjustified_advance_policy = "block"
        self._pay(50, type="expense", category_id=self.material.id, employee_id=self.employee.id)
        # a receipt waiting for the accountant is not an unjustified advance
        self._pay(200, type="advance", employee_id=self.employee.id)
        with self.assertRaisesRegex(UserError, "did not justify"), self.cr.savepoint():
            self._pay(10, type="advance", employee_id=self.employee.id)
        # but the receipts are still paid
        self._pay(20, type="expense", category_id=self.material.id, employee_id=self.employee.id)

    def test_invalidated_report_keeps_the_cash_move(self):
        line = self._pay(100, type="expense", category_id=self.material.id, employee_id=self.employee.id)
        deduction = self._deduction(line)
        deduction.validate_expenses()
        deduction.invalidate_expenses()
        self.assertTrue(line.exists())
        self.assertEqual(line.move_id.state, "posted")
        deduction.advance = 90
        with self.assertRaisesRegex(UserError, "must stay the same"):
            deduction.validate_advance()
        deduction.advance = 100
        deduction.validate_advance()
        self.assertEqual(deduction.state, "advance")
        self.assertEqual(deduction.employee_balance, 100)

    def test_cash_journal_that_records_the_advances_itself(self):
        self.cash_journal.expenses_no_payment_moves = True
        line = self._pay(200, type="advance", employee_id=self.employee.id)
        self.assertFalse(self._deduction(line))
        self.assertEqual(self._balances(line.move_id), {"531": -200, "542": 200})
        line = self._pay(100, type="expense", category_id=self.material.id, employee_id=self.employee.id)
        deduction = self._deduction(line)
        self.assertEqual((deduction.state, deduction.advance), ("draft", 0))
        deduction.validate_expenses()
        self.assertEqual(deduction.employee_balance, 200)

    def test_deleted_cash_move_cancels_the_report(self):
        manager_session = self.session
        line = self._pay(100, type="advance", employee_id=self.employee.id)
        deduction = self._deduction(line)
        manager_session.delete_cash_in_out(line.id, self.env.user.partner_id.id)
        self.assertFalse(line.exists())
        self.assertEqual(deduction.state, "cancel")
        self.assertEqual(deduction.employee_balance, 0)

        line = self._pay(100, type="expense", category_id=self.material.id, employee_id=self.employee.id)
        self._deduction(line).validate_expenses()
        with self.assertRaisesRegex(UserError, "already validated"):
            manager_session.delete_cash_in_out(line.id, self.env.user.partner_id.id)

    def test_receipt_with_vat_on_a_category_without_vat(self):
        self.taxi.tax_ids = False
        line = self._pay(50, type="expense", category_id=self.taxi.id, with_vat=True, employee_id=self.employee.id)
        messages = self._deduction(line).message_ids
        self.assertTrue(messages.filtered(lambda message: "has no VAT" in (message.body or "")))

    def test_draft_receipt_is_not_an_unjustified_advance(self):
        self.company.expenses_unjustified_advance_policy = "block"
        line = self._pay(50, type="expense", category_id=self.material.id, employee_id=self.employee.id)
        deduction = self._deduction(line)
        deduction.validate_expenses()
        deduction.invalidate_expenses()
        self.assertEqual(deduction.state, "draft")
        self._pay(200, type="advance", employee_id=self.employee.id)

    # Rules

    def test_who_can_pay(self):
        with self.assertRaises(AccessError):
            self._pay(10, user=self.other_cashier, type="expense", category_id=self.taxi.id)
        with self.assertRaises(AccessError):
            self.session.with_user(self.other_cashier).get_expense_cash_out_data()
        self._pay(10, user=self.env.user, type="expense", category_id=self.taxi.id)
        # the standard cash out keeps its own rule
        with self.assertRaises(AccessError):
            self.session.with_user(self.cashier).try_cash_in_out("out", 10, "x", False)
        self.config.expenses_cash_out = False
        with self.assertRaises(AccessError):
            self._pay(10, type="expense", category_id=self.taxi.id)

    def test_no_advance_to_themselves(self):
        self.employee.sudo().user_id = self.cashier
        with self.assertRaisesRegex(UserError, "to themselves"):
            self._pay(10, type="advance", employee_id=self.employee.id)
        self.employee.sudo().user_id = False
        with self.assertRaisesRegex(UserError, "to themselves"):
            self._pay(10, type="advance", employee_id=self.employee.id, extra_employee=self.employee)

    def test_logged_employee_stays_on_the_cash_move(self):
        if "employee_id" not in self.env["account.bank.statement.line"]._fields:
            self.skipTest("pos_hr is not installed")
        cashier_employee = self.env["hr.employee"].sudo().create({"name": "Ana Popescu"})
        line = self._pay(10, type="expense", category_id=self.taxi.id, extra_employee=cashier_employee)
        self.assertEqual(line.employee_id, cashier_employee)
        self.assertEqual(self._balances(line.move_id), {"531": -10, "624": 10})

    def test_refused_payments(self):
        self.config.expenses_cash_out_limit = 100
        taxi = {"type": "expense", "category_id": self.taxi.id}
        self._pay(100, **taxi)
        with self.assertRaisesRegex(UserError, "limit"):
            self._pay(100.01, **taxi)
        for amount in (0, -5):
            with self.assertRaisesRegex(UserError, "greater than zero"):
                self._pay(amount, **taxi)
        with self.assertRaisesRegex(UserError, "description"):
            self._pay(5, reason=" ", **taxi)
        with self.assertRaisesRegex(UserError, "image or a PDF"):
            self._pay(5, document={"name": "x.pdf", "data": base64.b64encode(b"<html></html>").decode()}, **taxi)
        self.config.expenses_document_required = True
        with self.assertRaisesRegex(UserError, "Attach the receipt"):
            self._pay(5, **taxi)
        self._pay(5, document={"name": "x.pdf", "data": PDF}, **taxi)
        self.config.expenses_category_ids = self.material
        with self.assertRaisesRegex(UserError, "category"):
            self._pay(5, **taxi)
        self.config.expenses_cash_out_advance = False
        with self.assertRaisesRegex(UserError, "not allowed"):
            self._pay(5, type="advance", employee_id=self.employee.id)
        with self.assertRaises(ValidationError):
            self.config.expenses_cash_out_limit = -1

    def test_data_for_the_cashier(self):
        self.config.expenses_cash_out_limit = 300
        data = self.session.with_user(self.cashier).get_expense_cash_out_data()
        self.assertEqual(
            {c["name"]: c["needs_deduction"] for c in data["categories"]}, {"Materials": True, "Taxi": False}
        )
        self.assertIn({"id": self.employee.id, "name": "Dan Moldovan"}, data["employees"])
        self.assertTrue(data["allow_advance"])
        self.assertEqual(data["limit"], 300)

    def test_closing_counts_the_expenses(self):
        self._pay(45, type="expense", category_id=self.taxi.id)
        self._pay(200, type="advance", employee_id=self.employee.id)
        session = self.session.with_user(self.cashier)
        data = session.get_closing_control_data()
        self.assertEqual(data["default_cash_details"]["amount"], 255)
        session.close_session_from_ui({data["default_cash_details"]["id"]: 255})
        self.assertEqual(self.session.state, "closed")
        self.assertEqual(self.session.closing_balance, 255)
        # the opening amount, the expense and the advance: no cash correction at the closing
        self.assertEqual(self.session.bank_statement_line_ids.sorted("amount").mapped("amount"), [-200, -45, 500])
