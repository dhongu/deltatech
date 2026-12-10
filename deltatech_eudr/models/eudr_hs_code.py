# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models

COMMODITIES = [
    ("wood", "Wood"),
    ("cattle", "Cattle"),
    ("cocoa", "Cocoa"),
    ("coffee", "Coffee"),
    ("oil_palm", "Oil palm"),
    ("rubber", "Rubber"),
    ("soya", "Soya"),
]


class EudrHsCode(models.Model):
    _name = "eudr.hs.code"
    _description = "EUDR Annex I heading"
    _order = "code"
    _rec_names_search = ("code", "name")

    code = fields.Char(required=True, index=True, help="CN/HS heading as listed in Annex I (2 to 10 digits).")
    name = fields.Char(string="Description", required=True, translate=True)
    commodity = fields.Selection(COMMODITIES, required=True, default="wood")
    exclusion_note = fields.Text(
        translate=True,
        help="Goods of this heading that are outside the scope of the regulation "
        "(used/second-hand, waste, packaging, samples).",
    )
    active = fields.Boolean(default=True)

    _code_uniq = models.Constraint("unique(code)", "The heading must be unique.")

    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.code} {record.name}"
