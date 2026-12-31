# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.tools.safe_eval import safe_eval


class StockMove(models.Model):
    _inherit = "stock.move"

    def update_prices(self):
        if self.purchase_line_id and self.product_id == self.purchase_line_id.product_id:
            get_str = self.env["ir.config_parameter"].sudo().get_str
            update_product_price = get_str("purchase.update_product_price", default="False")
            update_product_price = safe_eval(update_product_price)
            update_list_price = get_str("purchase.update_list_price", default="False")
            update_list_price = safe_eval(update_list_price)

            # este neindicat de a se forta actualizarea pretului standard
            update_standard_price = get_str("purchase.update_standard_price", default="False")
            update_standard_price = safe_eval(update_standard_price)

            company = self.company_id
            price_unit = self.purchase_line_id.with_context(date=self.date)._get_stock_move_price_unit(
                at_date=self.date
            )
            self.product_id.with_company(company).write({"last_purchase_price": price_unit})
            self.write({"price_unit": price_unit})  # mai trebuie sa pun o conditie de status ?
            # update price form last receipt
            from_currency = company.currency_id
            seller_ids = self.product_id.seller_ids or self.product_id.product_tmpl_id.seller_ids
            for seller in seller_ids:
                if seller.partner_id == self.purchase_line_id.order_id.partner_id.commercial_partner_id and (
                    seller.product_id == self.product_id or not seller.product_id
                ):
                    if seller.min_qty <= 1.0 and seller.date_start is False and seller.date_end is False:
                        # conversia ar trebui deja sa fie facuta de _get_stock_move_price_unit()
                        to_currency = seller.currency_id or company.currency_id
                        seller_price_unit = from_currency._convert(
                            price_unit,
                            to_currency,
                            company,
                            self.date,
                        )
                        # the price is expressed in the product UoM, the vendor price in its own UoM
                        seller_uom = seller.uom_id or self.product_id.uom_id
                        seller_price_unit = self.product_id.uom_id._compute_price(seller_price_unit, seller_uom)
                        # the receipt price is net of the line discount: the vendor price is the gross
                        # price and keeps the discount of the line, otherwise it is applied twice (#4104)
                        discount = self.purchase_line_id.discount
                        if update_product_price and discount < 100:
                            seller.write(
                                {
                                    "price": seller_price_unit / (1 - discount / 100),
                                    "discount": discount,
                                }
                            )

            if update_list_price:
                self.product_id.product_tmpl_id.with_company(company).onchange_last_purchase_price()

            # pretul standard se actualizeaza prin rutinele standard. Aici este o fortare pe ultimul pret
            if update_standard_price:
                self.product_id.with_context(disable_auto_svl=True).write({"standard_price": price_unit})

    def _action_done(self, cancel_backorder=False):
        for move in self.filtered(lambda move: move._is_in()):
            move.update_prices()
        return super()._action_done(cancel_backorder)
