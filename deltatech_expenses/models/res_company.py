# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    expenses_unjustified_advance_policy = fields.Selection(
        [("warn", "Warning"), ("block", "Blocking")],
        string="New Advance with an Unjustified One",
        default="warn",
        required=True,
        help="What happens when an advance is given to an employee who did not justify the previous one "
        "(Decree 209/1976 art. 30): a warning on the expense report, or the advance is refused unless the "
        "exception allowed by law is checked.",
    )
    expenses_deadline_user_id = fields.Many2one(
        "res.users",
        string="Overdue Advances Responsible",
        help="Receives an activity for each advance not justified in time. Without it, the activity goes to "
        "the user who approved the advance.",
    )
