# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import fields, models


class PosOrderReport(models.Model):
    _inherit = "report.pos.order"

    vat_tax_id = fields.Many2one("account.tax", string="VAT", readonly=True)
    vat_tax_group_id = fields.Many2one("account.tax.group", string="VAT Rate", readonly=True)

    def _select(self):
        return (
            super()._select()
            + """
                , vat_tax.id AS vat_tax_id
                , vat_tax.tax_group_id AS vat_tax_group_id
            """
        )

    def _from(self):
        # pos.order.line.vat_tax_id holds the VAT actually applied, after the order's
        # fiscal position - not the product's original tax kept in tax_ids.
        return (
            super()._from()
            + """
                LEFT JOIN account_tax vat_tax ON vat_tax.id = l.vat_tax_id
            """
        )
