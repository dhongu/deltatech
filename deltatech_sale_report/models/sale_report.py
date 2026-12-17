from odoo import fields, models


class SaleReport(models.Model):
    _inherit = "sale.report"

    # Personal data: readable only by sales managers (personal data protection)
    partner_email = fields.Char(string="Partner Email", readonly=True, groups="sales_team.group_sale_manager")

    def _select_dict(self, table):
        return super()._select_dict(table) | {
            "partner_email": table.order_id.partner_id.email,
        }

    def _groupby_list(self, table):
        return super()._groupby_list(table) + [table.order_id.partner_id.email]
