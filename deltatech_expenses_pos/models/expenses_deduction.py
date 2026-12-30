# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.exceptions import UserError

from odoo.addons.deltatech_expenses.models.deltatech_expenses_deduction import (
    DeltatechExpensesDeduction as DeltatechExpensesDeductionBase,
)


class DeltatechExpensesDeduction(models.Model):
    _inherit = "deltatech.expenses.deduction"

    _WORKFLOW_FIELDS = (
        *DeltatechExpensesDeductionBase._WORKFLOW_FIELDS,
        "pos_cash_line_id",
        "pos_session_name",
        "pos_receipt",
    )

    # banii au ieșit prin sesiunea POS: linia ei e nota avansului, decontul nu mai face alta
    pos_cash_line_id = fields.Many2one(
        "account.bank.statement.line", string="POS Cash Move", readonly=True, copy=False, index="btree_not_null"
    )
    # nume, nu legătură: angajatul își vede decontul fără drepturi pe sesiunile POS
    pos_session_name = fields.Char(string="Paid from the POS Session", readonly=True, copy=False)
    pos_receipt = fields.Boolean(
        string="Paid on a Receipt",
        readonly=True,
        copy=False,
        help="The money was paid from the POS on a receipt already brought by the employee, so it is not an "
        "unjustified advance.",
    )

    def _pos_advance_matches(self):
        self.ensure_one()
        line = self.pos_cash_line_id
        return (
            self.currency_id == line.currency_id
            and self.currency_id.compare_amounts(self.advance, -line.amount) == 0
            and self.date_advance == line.date
            and self.partner_id == line.partner_id
            and self.expense_journal_id.default_account_id in line.move_id.line_ids.account_id
        )

    def _post_advance_move(self):
        if not self.pos_cash_line_id:
            return super()._post_advance_move()
        if not self._pos_advance_matches():
            raise UserError(
                self.env._(
                    "The advance of the expense report %(number)s was paid from the POS session %(session)s. Its "
                    "amount, date, employee and account must stay the same as on the cash move: %(amount)s, "
                    "%(date)s, %(employee)s.",
                    number=self._deduction_label(),
                    session=self.pos_session_name,
                    amount=self.currency_id.format(-self.pos_cash_line_id.amount),
                    date=self.pos_cash_line_id.date,
                    employee=self.pos_cash_line_id.partner_id.display_name,
                )
            )
        return self.pos_cash_line_id.move_id

    def _compute_move_ids(self):
        res = super()._compute_move_ids()
        for expenses in self.filtered("pos_cash_line_id"):
            expenses.move_ids |= expenses.pos_cash_line_id.move_id.line_ids
        return res

    def _check_unjustified_advance(self):
        # bonul e deja adus: plata lui nu e un avans nou (Decret 209/1976 art. 30)
        if self.pos_receipt:
            return
        return super()._check_unjustified_advance()

    def _get_unjustified_advances(self):
        deductions, balance = super()._get_unjustified_advances()
        # soldul 542 conține și bonurile nevalidate încă de contabil, și chiar avansul acestui decont
        receipts = self.sudo().search(
            [
                ("id", "!=", self._origin.id),
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("state", "in", ("draft", "advance")),
                ("pos_receipt", "=", True),
            ]
        )
        cash_lines = receipts.pos_cash_line_id
        if self.state == "draft":
            cash_lines |= self.sudo().pos_cash_line_id
        if cash_lines and balance:
            justified = -sum(cash_lines.mapped("amount"))
            balance = max(self.company_id.currency_id.round(balance - justified), 0.0)
        return deductions - receipts, balance
