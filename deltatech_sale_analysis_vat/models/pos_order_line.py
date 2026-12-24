# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class PosOrderLine(models.Model):
    _inherit = "pos.order.line"

    # Stored so that the Point of Sale Analysis (an SQL view) can group by the VAT the
    # sale was actually taxed with. `tax_ids` keeps the product's original taxes; the
    # fiscal position of the order is applied only at runtime (tax_ids_after_fiscal_position).
    # The value is frozen once computed: a later change in the fiscal position's tax
    # mapping does not rewrite the VAT of past sales.
    vat_tax_id = fields.Many2one(
        "account.tax",
        string="VAT",
        compute="_compute_vat_tax_id",
        store=True,
        readonly=True,
        index="btree_not_null",
    )

    @api.depends("tax_ids", "order_id.fiscal_position_id")
    def _compute_vat_tax_id(self):
        for line in self:
            taxes = line.order_id.fiscal_position_id.map_tax(line.tax_ids)
            # Only percentage taxes are VAT; fixed taxes (green tax, deposit return scheme)
            # are left out. When the fiscal position maps one tax to several, the first one
            # by sequence is the VAT rate. No tax left (exemption by removal) means no VAT.
            vat_taxes = taxes.filtered(lambda tax: tax.amount_type == "percent")
            line.vat_tax_id = vat_taxes.sorted(lambda tax: (tax.sequence, tax.id))[:1]
