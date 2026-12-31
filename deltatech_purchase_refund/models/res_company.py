# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    purchase_split_refund = fields.Boolean(
        string="Separate Vendor Credit Note for Returns",
        help="When the purchase orders billed together have both quantities to bill and quantities to refund, "
        "Create Bills makes a vendor bill and a vendor credit note instead of one document with negative lines.",
    )
