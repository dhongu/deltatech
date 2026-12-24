# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.exceptions import UserError


class DeltatechExpensesDeduction(models.Model):
    _inherit = "deltatech.expenses.deduction"

    def _eligible_hr_expenses(self):
        """Cheltuielile hr.expense ale angajatului care pot fi preluate în decont:
        aprobate/depuse, fără notă contabilă proprie, nelegate de alt decont și plătite de angajat.

        Cheltuielile plătite de companie (payment_mode=company_account) nu se decontează din avansul
        angajatului: rămân pe fluxul standard hr_expense, care înregistrează plata companiei (EXPHR-002)."""
        self.ensure_one()
        if not self.employee_id:
            return self.env["hr.expense"]
        return self.env["hr.expense"].search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("expenses_deduction_id", "=", False),
                ("state", "in", ("submitted", "approved")),
                ("account_move_id", "=", False),
                ("payment_mode", "=", "own_account"),
            ]
        )

    def _hr_expense_amount(self, expense):
        """Suma brută a cheltuielii hr.expense, exprimată în moneda decontului (moneda liniei).

        `total_amount` e în moneda companiei, `total_amount_currency` în moneda cheltuielii; linia
        de decont are suma în moneda decontului, deci nu se copiază orbește unul dintre ele:
        - aceeași monedă ca decontul: suma din document, fără conversie;
        - decontul în moneda companiei: contravaloarea din cheltuială (`total_amount`);
        - altfel conversie la cursul de la data cheltuielii."""
        self.ensure_one()
        deduction_currency = self.currency_id or self.company_id.currency_id
        if expense.currency_id == deduction_currency:
            return expense.total_amount_currency
        if deduction_currency == self.company_id.currency_id:
            return expense.total_amount
        return expense.currency_id._convert(
            expense.total_amount_currency, deduction_currency, self.company_id, expense.date or self.date_advance
        )

    def _import_hr_expenses(self, expenses):
        """Creează linii de decont din cheltuielile hr.expense date și le leagă de decont
        (setând expenses_deduction_id), astfel încât contabilizarea să se facă doar aici.

        Re-validează explicit criteriile de eligibilitate pe TOT ce i se dă (nu doar filtrul din
        wizard, care e doar o preîncărcare): un apel care primește cheltuieli ale altui angajat,
        altei companii, aflate într-o stare neeligibilă sau deja contabilizate este respins, chiar
        dacă interfața ar permite selecția lor (tichet POPVAL-COS)."""
        self.ensure_one()
        if self.state not in ("draft", "advance"):
            # `action_open_import_hr_expenses` verifică asta la deschiderea wizard-ului, dar
            # `action_import`-ul wizard-ului apelează direct această metodă — fără acest guard,
            # un decont deja Finalizat/Anulat ar putea primi în continuare linii noi (runda 2,
            # tichet POPVAL-COS).
            raise UserError(
                self.env._("Expenses can only be added to an expenses deduction in Draft or Advance state.")
            )
        line_model = self.env["deltatech.expenses.deduction.line"]
        expenses = expenses.filtered(lambda e: not e.expenses_deduction_id)
        invalid = expenses.filtered(
            lambda e: e.employee_id != self.employee_id
            or e.company_id != self.company_id
            or e.state not in ("submitted", "approved")
            or e.account_move_id
            # o plată a companiei nu se transformă în consum din avansul angajatului (EXPHR-002)
            or e.payment_mode != "own_account"
        )
        if invalid:
            raise UserError(
                self.env._(
                    "The following expenses cannot be added to this expenses deduction (different "
                    "employee or company, ineligible state, already posted or paid by the company): %s",
                    ", ".join(invalid.mapped("name")),
                )
            )
        for expense in expenses:
            # Suma liniei de decont e mereu brută (TVA inclus), indiferent de flag-ul price_include
            # al taxelor: linia extrage singură baza și TVA-ul, la fel ca hr.expense.
            line_model.create(
                {
                    "expenses_deduction_id": self.id,
                    "hr_expense_id": expense.id,
                    "name": expense.name,
                    "date": expense.date,
                    "amount": self._hr_expense_amount(expense),
                    "tax_ids": [(6, 0, expense.tax_ids.ids)],
                    "partner_id": expense.vendor_id.id,
                    "expense_account_id": expense.account_id.id,
                    "analytic_distribution": expense.analytic_distribution,
                    "type": "expenses",
                }
            )
        if expenses:
            expenses.sudo().write({"expenses_deduction_id": self.id})
        return True

    def action_open_import_hr_expenses(self):
        self.ensure_one()
        if self.state not in ("draft", "advance"):
            raise UserError(
                self.env._("Expenses can only be added to an expenses deduction in Draft or Advance state.")
            )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Get HR Expenses"),
            "res_model": "deltatech.expenses.import.hr",
            "view_mode": "form",
            "target": "new",
            "context": {"default_expenses_deduction_id": self.id},
        }

    def _release_imported_lines(self):
        res = super()._release_imported_lines()
        # eliberăm cheltuielile hr.expense preluate: ștergem liniile importate, iar override-ul
        # unlink dezleagă cheltuiala (expenses_deduction_id=False), redevenind disponibilă pentru
        # fluxul standard sau o nouă preluare. Liniile introduse manual rămân pentru re-validare.
        self.expenses_line_ids.filtered("hr_expense_id").unlink()
        return res


class DeltatechExpensesDeductionLine(models.Model):
    _inherit = "deltatech.expenses.deduction.line"

    hr_expense_id = fields.Many2one(
        "hr.expense",
        string="HR Expense",
        copy=False,
        readonly=True,
        help="The HR expense this line was taken from.",
    )

    def unlink(self):
        # eliberăm cheltuielile hr.expense preluate, ca să nu rămână blocate de la postarea standard
        linked_expenses = self.mapped("hr_expense_id")
        res = super().unlink()
        if linked_expenses:
            linked_expenses.sudo().write({"expenses_deduction_id": False})
        return res
