# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import base64
import binascii

from odoo import fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools.mimetypes import guess_mimetype

DOCUMENT_MAX_SIZE = 10 * 1024 * 1024
DOCUMENT_MIMETYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
    "application/pdf": "pdf",
}


class PosSession(models.Model):
    _inherit = "pos.session"

    def _check_expense_cash_out_access(self):
        self.ensure_one()
        user = self.env.user
        manager = user.has_group("point_of_sale.group_pos_manager")
        if not self.config_id.expenses_cash_out or not (
            manager or (user == self.user_id and user.has_group("point_of_sale.group_pos_user"))
        ):
            raise AccessError(
                self.env._("Only the user of the session or a POS manager can pay expenses from the cash drawer.")
            )
        if self.state not in ("opened", "closing_control"):
            raise UserError(self.env._("The session %s is not open.", self.name))

    def get_expense_cash_out_data(self):
        """What the cashier can choose; read as superuser, only names: they have no access to HR or accounting."""
        self._check_expense_cash_out_access()
        session = self.sudo()
        employees = session.env["hr.employee"].search([("company_id", "=", session.company_id.id)], order="name, id")
        return {
            "categories": [
                {"id": category.id, "name": category.name, "needs_deduction": category.needs_deduction}
                for category in session.config_id._get_expenses_categories()
            ],
            "employees": [{"id": employee.id, "name": employee.name} for employee in employees],
            "allow_advance": session.config_id.expenses_cash_out_advance,
            "limit": session.config_id.expenses_cash_out_limit,
            "document_required": session.config_id.expenses_document_required,
        }

    def try_cash_in_out(self, _type, amount, reason, partner_id, **kwargs):
        # aceeași metodă ca „Cash Out”: modulele care trimit mișcarea la casa de marcat continuă să meargă
        expense = kwargs.pop("expense", None)
        if not expense:
            return super().try_cash_in_out(_type, amount, reason, partner_id, **kwargs)
        self._check_expense_cash_out_access()
        return self.sudo()._expense_cash_out(amount, (reason or "").strip(), expense, kwargs.get("employee_id"))

    def _expense_cash_out(self, amount, reason, expense, cashier_employee_id=False):
        """Pay an expense or an advance from the drawer. The cash move of the session is the only cash entry:
        its counterpart is the expense account (services) or 542, with an expense report of the employee."""
        self.ensure_one()
        config = self.config_id
        advance = expense.get("type") == "advance"
        self._check_expense_cash_out_amount(amount, reason)
        category = self.env["deltatech.expenses.pos.category"]
        if advance:
            if not config.expenses_cash_out_advance:
                raise UserError(self.env._("Employee advances are not allowed in this point of sale."))
        else:
            category = config._get_expenses_categories().filtered(lambda c: c.id == expense.get("category_id"))
            if not category:
                raise UserError(self.env._("Choose an expense category."))
        with_vat = not advance and bool(expense.get("with_vat"))
        needs_deduction = advance or with_vat or category.needs_deduction
        document = self._read_expense_document(expense)
        if not document and not advance and config.expenses_document_required:
            raise UserError(self.env._("Attach the receipt of the expense."))

        partner = self.env["res.partner"]
        if needs_deduction:
            employee = self._get_expense_employee(expense.get("employee_id"))
            partner = employee.work_contact_id
            if advance:
                self._check_expense_own_advance(employee, cashier_employee_id)
            journal = config._get_expenses_journal()
            account = journal.default_account_id
        else:
            account = category.expense_account_id

        cash_pm = self.config_id._get_cash_payment_method().with_company(self.company_id)
        payment_ref = f"{self.name}-out-{reason}"
        line = cash_pm._create_payment_line(self, -amount, account, payment_ref, partner).move_id.statement_line_id
        if cashier_employee_id and "employee_id" in line._fields:
            line.employee_id = cashier_employee_id  # pos_hr
        documented = line.move_id
        if needs_deduction:
            deduction = self._create_expense_deduction(line, employee, journal, category, reason, with_vat)
            if deduction:
                documented = [line.move_id, deduction]
        if document:
            for record in documented:
                self.env["ir.attachment"].create({**document, "res_model": record._name, "res_id": record.id})

    def _check_expense_cash_out_amount(self, amount, reason):
        currency = self.company_id.currency_id
        journal = self.config_id._get_cash_payment_method().journal_id
        if not journal:
            raise UserError(self.env._("There is no cash payment method for this PoS Session"))
        if (journal.currency_id or currency) != currency:
            raise UserError(
                self.env._("Expenses are paid only from a cash journal in %(currency)s.", currency=currency.name)
            )
        if not isinstance(amount, int | float) or currency.compare_amounts(amount, 0) <= 0:
            raise UserError(self.env._("The amount must be greater than zero."))
        limit = self.config_id.expenses_cash_out_limit
        if limit and currency.compare_amounts(amount, limit) > 0:
            raise UserError(
                self.env._("The limit for one payment from this cash drawer is %s.", currency.format(limit))
            )
        if not reason:
            raise UserError(self.env._("Fill in the description."))

    def _get_expense_employee(self, employee_id):
        employee = self.env["hr.employee"].search(
            [("id", "=", employee_id or 0), ("company_id", "=", self.company_id.id)]
        )
        if not employee:
            raise UserError(self.env._("Choose the employee who receives the money."))
        if not employee.work_contact_id:
            raise UserError(self.env._("The employee %s does not have a work contact.", employee.name))
        return employee

    def _check_expense_own_advance(self, employee, cashier_employee_id):
        # cu autentificare pe angajați (pos_hr), casierul e angajatul curent, nu doar utilizatorul Odoo
        if employee.user_id == self.env.user or employee.id == cashier_employee_id:
            raise UserError(self.env._("A cashier cannot give an advance to themselves."))

    def _read_expense_document(self, expense):
        document = expense.get("document")
        if not document:
            return False
        try:
            raw = base64.b64decode(document.get("data") or "", validate=True)
        except (binascii.Error, ValueError):
            raw = b""
        mimetype = guess_mimetype(raw) if raw else ""
        if mimetype not in DOCUMENT_MIMETYPES:
            raise UserError(self.env._("The document must be an image or a PDF file."))
        if len(raw) > DOCUMENT_MAX_SIZE:
            raise UserError(self.env._("The document is larger than 10 MB."))
        name = document.get("name") or f"document.{DOCUMENT_MIMETYPES[mimetype]}"
        return {"name": name, "raw": raw, "mimetype": mimetype}

    def _create_expense_deduction(self, line, employee, journal, category, reason, with_vat):
        """The expense report of the money paid. A receipt already brought is added on it, so the accountant
        only has to check and validate it."""
        cash_journal = (
            self.config_id.expenses_settlement_journal_id or self.config_id._get_cash_payment_method().journal_id
        )
        # casa înregistrează singură avansurile pe 542 (bifa de pe jurnal): soldul se urmărește pe angajat
        no_payment_moves = cash_journal.expenses_no_payment_moves
        if no_payment_moves and not category:
            return False
        lines = [
            fields.Command.create(
                {
                    "type": "expenses",
                    "name": reason,
                    "date": line.date,
                    "amount": -line.amount,
                    "expense_account_id": category.expense_account_id.id,
                    "tax_ids": [fields.Command.set(category.tax_ids.ids if with_vat else [])],
                }
            )
        ]
        deduction = (
            self.env["deltatech.expenses.deduction"]
            .with_company(self.company_id)
            .create(
                {
                    "company_id": self.company_id.id,
                    "employee_id": employee.id,
                    "date_advance": line.date,
                    "date_expense": line.date,
                    "settlement_mode": "cash",
                    "journal_id": cash_journal.id,
                    "expense_journal_id": journal.id,
                    "advance": 0.0 if no_payment_moves else -line.amount,
                    "note": reason,
                    "pos_cash_line_id": line.id,
                    "pos_session_name": self.name,
                    "pos_receipt": bool(category),
                    "expenses_line_ids": lines if category else [],
                }
            )
        )
        if with_vat and not category.tax_ids:
            deduction.message_post(
                body=self.env._(
                    "The receipt has the VAT code of the company, but the category %s has no VAT. Check the VAT of "
                    "the line before validating.",
                    category.name,
                )
            )
        if not no_payment_moves:
            deduction.validate_advance()
        return deduction
