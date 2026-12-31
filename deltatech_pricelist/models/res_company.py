# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class Company(models.Model):
    _inherit = "res.company"

    price_currency_id = fields.Many2one(
        "res.currency",
        string="Price List Currency",
        help="Currency of the product prices. When empty on creation it is the company currency.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        # the price list currency defaults to the company currency, not to a fixed currency
        for company, vals in zip(companies, vals_list, strict=True):
            if not vals.get("price_currency_id"):
                company.price_currency_id = company.currency_id
        return companies
