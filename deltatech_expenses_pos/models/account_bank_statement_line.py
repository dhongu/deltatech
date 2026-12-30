# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.exceptions import UserError


class AccountBankStatementLine(models.Model):
    _inherit = "account.bank.statement.line"

    def unlink(self):
        """A cash move deleted from the POS takes its expense report with it."""
        deductions = self.env["deltatech.expenses.deduction"].sudo().search([("pos_cash_line_id", "in", self.ids)])
        done = deductions.filtered(lambda deduction: deduction.state == "done")
        if done:
            raise UserError(
                self.env._(
                    "The cash move cannot be deleted: its expense report %s is already validated. Invalidate the "
                    "expense report first.",
                    done[0].number,
                )
            )
        for deduction in deductions:
            deduction.message_post(
                body=self.env._("Cancelled: the cash move was deleted from the session %s.", deduction.pos_session_name)
            )
        deductions.write({"state": "cancel", "pos_cash_line_id": False})
        return super().unlink()
