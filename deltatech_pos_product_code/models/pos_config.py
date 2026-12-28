# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    product_card_code = fields.Selection(
        [
            ("none", "None"),
            ("reference", "Internal Reference"),
            ("barcode", "Barcode"),
            ("reference_barcode", "Internal Reference, else Barcode"),
        ],
        string="Code on the Product Card",
        default="none",
        required=True,
    )
    line_show_reference = fields.Boolean(
        string="Internal Reference on the Lines",
        help="Write [REFERENCE] before the product name on the order lines, on the Odoo receipt and on the "
        "invoice of the order.",
    )
