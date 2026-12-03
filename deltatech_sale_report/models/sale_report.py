from odoo import fields, models


class SaleReport(models.Model):
    _inherit = "sale.report"

    # Personal data: readable only by sales managers (personal data protection)
    partner_email = fields.Char(string="Partner Email", groups="sales_team.group_sale_manager")

    def _select_additional_fields(self):
        res = super()._select_additional_fields()
        res["partner_email"] = "partner.email"
        return res

    def _group_by_sale(self):
        # Extend the original _group_by_sale method to include partner_email
        group_by_ = super()._group_by_sale()
        group_by_ += ", partner.email"
        return group_by_
