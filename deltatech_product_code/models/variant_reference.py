# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    variant_code_separator = fields.Selection(
        [("-", "Hyphen (-)"), (".", "Dot (.)"), ("/", "Slash (/)"), ("none", "No separator")],
        string="Variant Reference Separator",
        default="-",
        required=True,
        help="Separator between the reference root of the product and the codes of the attribute values.",
    )


class ProductAttribute(models.Model):
    _inherit = "product.attribute"

    use_in_reference = fields.Boolean(
        string="Use in Variant Reference",
        help="The code of the attribute value is added to the internal reference of the variants "
        "of the products that have a reference root. The attribute sequence gives the order.",
    )


class ProductAttributeValue(models.Model):
    _inherit = "product.attribute.value"

    # not named "code": deltatech_mrp_bom_formula uses that name for formula identifiers
    reference_code = fields.Char(help="Short code used in the internal reference of the variants, e.g. RED or XL.")
