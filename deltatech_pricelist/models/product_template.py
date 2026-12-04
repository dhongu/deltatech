# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from odoo import models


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
