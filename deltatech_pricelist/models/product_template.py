# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.tools import SQL


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _compute_currency_id(self):
        main_company = self.env["res.company"]._get_main_company()
        for template in self:
            company = template.company_id.sudo()
            template.currency_id = (
                company.price_currency_id
                or company.currency_id
                or main_company.price_currency_id
                or main_company.currency_id
            )

    def _compute_sql_currency_id(self, table):
        # în 20 currency_id are și variantă SQL (căutare/grupare/ordonare): aceeași regulă ca în Python
        main_company = self.env["res.company"]._get_main_company()
        return SQL(
            "COALESCE(%s, %s, %s, %s)",
            table.company_id.price_currency_id,
            table.company_id.currency_id,
            main_company.price_currency_id.id,
            main_company.currency_id.id,
        )
