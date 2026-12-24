# ©  2024 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.http import request
from odoo.tools import float_compare


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _get_website_taxes(self, product_or_template):
        """Taxes of the product mapped by the current fiscal position (as website_sale does)."""
        product_taxes = product_or_template.sudo().taxes_id._filter_taxes_by_company(self.env.company)
        fiscal_position = request.fiscal_position if request else None
        if fiscal_position:
            return product_taxes, fiscal_position.map_tax(product_taxes)
        return product_taxes, product_taxes

    def _get_price_for_comparison(self, product_or_template, website, price=None):
        """Return the sale price on the same basis as the one displayed on the product page.

        ``price`` is the pricelist price (as returned by ``_get_contextual_price``, taxes excluded
        unless the product taxes are price included). It is converted to tax included/excluded
        according to ``website.show_line_subtotals_tax_selection``, exactly like website_sale does.
        """
        if price is None:
            price = product_or_template._get_contextual_price()
        product_taxes, taxes = self._get_website_taxes(product_or_template)
        if not product_taxes:
            return price
        return self._apply_taxes_to_price(
            price, website.currency_id, product_taxes, taxes, product_or_template, website=website
        )

    def _get_cost_price_for_comparison(self, product_or_template, website, date=None):
        if not date:
            date = fields.Date.context_today(self)
        cost_price = product_or_template.sudo().standard_price

        # ``cost_price_include_tax`` says whether the stored cost is a gross amount. It does not depend
        # on the ``price_include`` flag of the taxes, so the semantic is forced explicitly below.
        website_tax_included = website.show_line_subtotals_tax_selection == "tax_included"
        cost_tax_included = website.cost_price_include_tax

        if website_tax_included != cost_tax_included:
            _product_taxes, taxes = self._get_website_taxes(product_or_template)
            partner = self.env.user.partner_id
            if website_tax_included:
                # The cost is net: add the taxes (amount is the base of the computation).
                cost_price = taxes.with_context(force_price_include=False).compute_all(
                    cost_price, product=product_or_template, partner=partner
                )["total_included"]
            else:
                # The cost is gross: remove the taxes (amount already contains the taxes).
                cost_price = taxes.with_context(force_price_include=True).compute_all(
                    cost_price, product=product_or_template, partner=partner
                )["total_excluded"]

        if website.currency_id != product_or_template.currency_id:
            cost_price = product_or_template.currency_id._convert(
                cost_price, website.currency_id, website.company_id, date
            )

        if website.cost_price_margin_percentage:
            cost_price = cost_price * (1 + website.cost_price_margin_percentage / 100.0)

        return cost_price

    def _is_price_below_cost(self, product_or_template, website, date=None):
        """True if the contextual price is lower than the cost (same price basis)."""
        price = self._get_price_for_comparison(product_or_template, website)
        cost_price = self.sudo()._get_cost_price_for_comparison(product_or_template, website, date)
        return float_compare(price, cost_price, precision_rounding=website.currency_id.rounding) < 0

    def _get_additionnal_combination_info(self, product_or_template, quantity, uom, date, website):
        res = super()._get_additionnal_combination_info(product_or_template, quantity, uom, date, website)

        if website.prevent_zero_price_sale:
            price = res["price"]
            cost_price = self.sudo()._get_cost_price_for_comparison(product_or_template, website, date)

            if float_compare(price, cost_price, precision_rounding=website.currency_id.rounding) < 0:
                res["prevent_zero_price_sale"] = True

        return res

    def _website_show_quick_add(self):
        res = super()._website_show_quick_add()
        if res:
            website = self.env["website"].get_current_website()
            if website.prevent_zero_price_sale:
                # The template cost is 0 when there are several variants: use the variants.
                variants = self.sudo().product_variant_ids or self
                # Hide the button only if the price is below the cost of every variant.
                if all(self._is_price_below_cost(variant, website) for variant in variants):
                    return False
        return res
