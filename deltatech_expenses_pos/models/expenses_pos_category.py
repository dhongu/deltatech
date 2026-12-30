# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class ExpensesPosCategory(models.Model):
    _name = "deltatech.expenses.pos.category"
    _description = "POS Expense Category"
    _order = "sequence, name, id"
    _check_company_auto = True

    # Conturile care au 531 ca pereche directă (OMFP 1802/2014, funcțiunea contului 531). Celelalte, ca materialele
    # (30x, 60x), întreținerea și reparațiile (611), trec prin 401 sau 542.
    _DIRECT_ACCOUNT_PREFIXES = ("612", "613", "622", "623", "624", "625", "626", "628")

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    expense_account_id = fields.Many2one(
        "account.account",
        string="Expense Account",
        required=True,
        check_company=True,
        domain="[('account_type', 'not in', ('asset_cash', 'asset_receivable', 'liability_payable', 'off_balance'))]",
    )
    tax_ids = fields.Many2many(
        "account.tax",
        string="VAT",
        check_company=True,
        domain="[('type_tax_use', '=', 'purchase')]",
        help="Used only for the receipts with the VAT code of the company.",
    )
    needs_deduction = fields.Boolean(
        string="Through Expense Report",
        compute="_compute_needs_deduction",
        help="The accounts paid directly from the cash register (612, 613, 622-626, 628) are posted at once. The "
        "other ones, such as materials or repairs, go through an expense report of the employee (542), validated by the accountant.",
    )

    @api.depends("expense_account_id", "company_id")
    def _compute_needs_deduction(self):
        for category in self:
            code = category.expense_account_id.with_company(category.company_id).code or ""
            category.needs_deduction = not code.startswith(self._DIRECT_ACCOUNT_PREFIXES)
