# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.tools.safe_eval import safe_eval


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        res = super().action_post()
        purchase_invoices = self.filtered(lambda inv: inv.move_type == "in_invoice")
        get_str = self.env["ir.config_parameter"].sudo().get_str
        force_price = safe_eval(get_str("purchase.force_price_at_validation", "False"))
        if purchase_invoices and force_price:
            for move in purchase_invoices:
                from_currency = move.currency_id
                company = move.company_id
                partner = move.partner_id.commercial_partner_id
                for line in move.invoice_line_ids.filtered("product_id"):
                    # only the pricing row that applies to this line (variant, quantity tier,
                    # company, validity dates) is updated, never the sibling rows (issue #4103)
                    seller = line.product_id.with_company(company)._get_seller_to_force_price(
                        partner,
                        line.quantity,
                        move.invoice_date or move.date,
                        line.product_uom_id,
                    )
                    if not seller:
                        continue
                    to_currency = seller.currency_id or company.currency_id
                    seller_price_unit = from_currency._convert(
                        line.price_unit,
                        to_currency,
                        company,
                        fields.Date.today(),
                    )
                    # the supplier price is expressed in the unit of the supplier pricing row
                    seller_uom = seller.uom_id or line.product_id.uom_id
                    if line.product_uom_id and line.product_uom_id != seller_uom:
                        seller_price_unit = line.product_uom_id._compute_price(seller_price_unit, seller_uom)
                    # the forced price is the gross price of the line: the discount of the
                    # line is kept with it, otherwise the negotiated net price is lost (#4104)
                    seller.write({"price": seller_price_unit, "discount": line.discount})
        return res
