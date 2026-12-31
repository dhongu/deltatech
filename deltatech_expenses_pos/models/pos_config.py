# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class PosConfig(models.Model):
    _inherit = "pos.config"

    expenses_cash_out = fields.Boolean(
        string="Expenses from the Cash Drawer",
        help="The user of the session can pay small expenses from the cash drawer.",
    )
    expenses_cash_out_advance = fields.Boolean(
        string="Employee Advances",
        help="The user of the session can also give cash advances (542) to employees.",
    )
    expenses_cash_out_limit = fields.Monetary(
        string="Limit per Payment", help="Internal limit for one payment. 0 = no limit."
    )
    expenses_document_required = fields.Boolean(
        string="Document Required",
        default=True,
        help="An expense is paid only with its receipt attached. The document is optional for advances.",
    )
    expenses_category_ids = fields.Many2many(
        "deltatech.expenses.pos.category",
        string="Expense Categories",
        check_company=True,
        help="Categories available in this point of sale. Empty = all of them.",
    )
    expenses_journal_id = fields.Many2one(
        "account.journal",
        string="Advances Journal (542)",
        domain="[('type', '=', 'general'), ('default_account_id.code', '=like', '542%')]",
        check_company=True,
        help="Journal with the account 542. Empty = the first one of the company.",
    )
    expenses_settlement_journal_id = fields.Many2one(
        "account.journal",
        string="Journal of the Differences",
        domain="[('type', '=', 'cash')]",
        check_company=True,
        help="Cash journal in which the accountant records what the employee returns or still receives when the "
        "expense report is validated. Choose the main cash register, because the journal of the point of sale is "
        "counted at the closing of its session. Empty = the cash journal of the point of sale.",
    )

    @api.constrains("expenses_cash_out_limit")
    def _check_expenses_cash_out_limit(self):
        if any(config.expenses_cash_out_limit < 0 for config in self):
            raise ValidationError(self.env._("The limit of a payment from the cash drawer cannot be negative."))

    def _get_expenses_categories(self):
        self.ensure_one()
        categories = self.expenses_category_ids.filtered("active")
        return categories or categories.search([("company_id", "=", self.company_id.id)])

    def _get_expenses_journal(self):
        self.ensure_one()
        journal = self.expenses_journal_id or self.env["account.journal"].with_company(self.company_id).search(
            [
                ("type", "=", "general"),
                ("company_id", "=", self.company_id.id),
                ("default_account_id.code", "=like", "542%"),
            ],
            limit=1,
        )
        if not journal.default_account_id:
            raise UserError(
                self.env._("Set the advances journal (542) in the settings of the point of sale %s.", self.name)
            )
        return journal
