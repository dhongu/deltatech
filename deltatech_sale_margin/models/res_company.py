# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    sale_margin_check_mode = fields.Selection(
        [
            ("block", "Block the sale"),
            ("warn", "Warn only"),
            ("off", "No check"),
        ],
        string="Selling below cost",
        default="block",
        required=True,
        help="How the system reacts when a sale order line falls below the "
        "purchase price or below the margin limit.\n\n"
        "• Block the sale: a line cannot be changed to a price below cost, and a new "
        "order below cost cannot be confirmed (unless the user belongs to the bypass "
        "groups). A cost that goes up after the quotation does not stop the "
        "confirmation, unless the check is set on confirmation only. This is the "
        "default.\n"
        "• Warn only: nothing is ever blocked. The line is flagged, the order "
        "shows a banner, and confirming it leaves a single note in the chatter. "
        "Use this when selling below cost is a normal part of the business "
        "(perishable goods, stock clearance, commercial gestures) and the point "
        "is to make it visible, not to prevent it.\n"
        "• No check: no flag, no banner, no block.",
    )
    sale_margin_current_cost = fields.Boolean(
        string="Today's cost on undelivered lines",
        help="The cost of the sale order lines that are not entirely delivered or invoiced follows "
        "the cost of the product: it is updated when the order is confirmed, with the Update Cost "
        "button and by the scheduled action. A cost typed by hand is kept.\n"
        "With the policy Block the sale, the price is also checked when the order is confirmed.",
    )
    sale_margin_quotation_days = fields.Integer(
        string="Quotations newer than (days)",
        default=90,
        help="The scheduled action updates only the quotations newer than this. 0 = no quotation.",
    )
    sale_margin_order_days = fields.Integer(
        string="Orders newer than (days)",
        default=365,
        help="The scheduled action updates only the confirmed orders newer than this. 0 = no order.",
    )
