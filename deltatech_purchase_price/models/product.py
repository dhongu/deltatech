# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.tools.safe_eval import safe_eval


class ProductProduct(models.Model):
    _inherit = "product.product"

    standard_price = fields.Float(tracking=True)
    last_purchase_price = fields.Float(digits="Product Price", tracking=True, company_dependent=True)

    @api.onchange("last_purchase_price", "trade_markup")
    def onchange_last_purchase_price(self):
        self.product_tmpl_id.onchange_last_purchase_price()

    def _get_seller_to_force_price(self, partner, quantity, date, uom):
        """Vendor pricing row to update when the purchase price is forced.

        Only one row is returned: the one of this vendor that applies to this
        variant, company and date (sibling variants, other companies and
        expired rows are never touched). Among them, a variant-specific row is
        preferred over a template-level one, then the highest quantity tier
        reached by ``quantity``. When the quantity reaches no tier (e.g. one
        unit bought against a row of one dozen), the base tier is updated.
        """
        self.ensure_one()
        sellers = self._get_filtered_sellers(partner_id=partner, quantity=None, date=date, uom_id=uom)
        if not sellers:
            return sellers
        reached = self._get_filtered_sellers(partner_id=partner, quantity=quantity, date=date, uom_id=uom) & sellers
        if reached:
            return reached.sorted(lambda s: (bool(s.product_id), s.min_qty, -s.sequence, -s.id), reverse=True)[:1]
        return sellers.sorted(lambda s: (not s.product_id, s.min_qty, s.sequence, s.id))[:1]


class ProductTemplate(models.Model):
    _inherit = "product.template"

    standard_price = fields.Float(tracking=True)
    list_price = fields.Float(tracking=True)
    last_purchase_price = fields.Float(
        digits="Product Price",
        compute="_compute_last_purchase_price",
        inverse="_inverse_last_purchase_price",
        search="_search_last_purchase_price",
        tracking=True,
        company_dependent=True,
        # Compute-ul citește seller_ids (product.supplierinfo) pentru template-urile
        # multi-variantă (fix tichet 8403). Câmpul e afișat indirect pe website prin
        # deltatech_price_categ (list_price_base = "last_purchase_price"), deci
        # recalcularea trebuie să ruleze ca sudo, altfel userul Public — care nu are
        # drept pe product.supplierinfo — primește 403 la /shop (tichet 8921).
        compute_sudo=True,
    )

    @api.depends("product_variant_ids.last_purchase_price", "seller_ids.price", "seller_ids.product_id")
    @api.depends_context("company")
    def _compute_last_purchase_price(self):
        # Single-variant (and variant-less) templates keep the native behaviour:
        # the template value mirrors its only variant. For multi-variant
        # templates the native helper would fall back to 0 (variants may hold
        # different costs), which leaves the template price at 0 and breaks the
        # markup-based sale price. Instead we surface the most recently updated
        # supplier price, regardless of variant (ticket 8403).
        single = self.filtered(lambda t: len(t.product_variant_ids) <= 1)
        single._compute_template_field_from_variant_field("last_purchase_price")
        for template in self - single:
            template.last_purchase_price = template._get_last_purchase_price_from_sellers()

    def _get_last_purchase_price_from_sellers(self):
        """Last purchase price to show on a multi-variant template.

        Picks the purchase price of the variant tied to the most recently
        updated vendor line (``product.supplierinfo``); a template-level vendor
        line falls back to the first variant. When no vendor line yields a
        price, falls back to the highest known purchase price across variants,
        so the template never collapses to 0 while any variant has a cost.
        """
        self.ensure_one()
        sellers = self.seller_ids.sorted(key=lambda s: s.write_date or s.create_date, reverse=True)
        for seller in sellers:
            variant = seller.product_id or self.product_variant_ids[:1]
            if variant.last_purchase_price:
                return variant.last_purchase_price
        prices = [p for p in self.product_variant_ids.mapped("last_purchase_price") if p]
        return max(prices) if prices else 0.0

    def _inverse_last_purchase_price(self):
        self._set_product_variant_field("last_purchase_price")

    def _search_last_purchase_price(self, operator, value):
        return [("product_variant_ids.last_purchase_price", operator, value)]

    @api.onchange("list_price")
    def onchange_list_price(self):
        self._recompute_trade_markup()

    def _recompute_trade_markup(self):
        """Derive the trade markup from the sale price (without taxes) and the last purchase price."""
        AccountTax = self.env["account.tax"]
        for product in self:
            if not product.last_purchase_price:
                continue
            list_price = AccountTax._fix_tax_included_price_company(
                product.list_price, product.taxes_id, AccountTax, product.company_id
            )
            product.trade_markup = (list_price - product.last_purchase_price) / product.last_purchase_price * 100

    @api.onchange("last_purchase_price")
    def _onchange_last_purchase_price_keep_list_price(self):
        # Without the automatic sale price update, the sale price stays as it is, so the markup must
        # follow the new purchase price; otherwise it keeps the value computed with the old one
        # (e.g. -98.23% left from a mistyped purchase price corrected afterwards).
        get_str = self.env["ir.config_parameter"].sudo().get_str
        if safe_eval(get_str("purchase.update_list_price", "False")):
            return
        self._recompute_trade_markup()

    @api.onchange("last_purchase_price", "trade_markup")
    def onchange_last_purchase_price(self):
        get_str = self.env["ir.config_parameter"].sudo().get_str
        change_list_price = safe_eval(get_str("purchase.update_list_price", "False"))
        if not change_list_price:
            return
        AccountTax = self.env["account.tax"]

        # The purchase price is company dependent: it is read in the active company (set with with_company()
        # by the supplier price update), so its currency and the conversion rate are those of the same company,
        # not of the default company of the user.
        company = self.env.company
        currency = company.currency_id
        date = self.env.context.get("date") or fields.Date.today()

        for product in self:
            if product.trade_markup:
                if not product.last_purchase_price:
                    product.last_purchase_price = product.standard_price
                if not product.trade_markup:
                    list_price = AccountTax._fix_tax_included_price_company(
                        product.list_price,
                        product.taxes_id,
                        AccountTax,
                        product.company_id,
                    )
                    if product.last_purchase_price:
                        trade_markup = (list_price - product.last_purchase_price) / product.last_purchase_price * 100
                        product.trade_markup = trade_markup
                list_price = product.last_purchase_price * (1 + product.trade_markup / 100)
                if any(tax.price_include for tax in product.taxes_id):
                    list_price = product.taxes_id.compute_all(list_price, quantity=1, handle_price_include=False)[
                        "total_included"
                    ]

                list_price = currency._convert(list_price, product.currency_id, company, date)
                list_price_round = safe_eval(get_str("sale.list_price_round", "2"))
                product.list_price = round(list_price, list_price_round)


class SupplierInfo(models.Model):
    _inherit = "product.supplierinfo"

    @api.model
    def default_get(self, fields):
        # the purchase product views pass default_price=standard_price:
        # a new vendor pricing row must not start at the product cost
        if "default_price" in self.env.context:
            self = self.with_context(default_price=0.0)  # pylint: disable=self-cls-assignment
        return super().default_get(fields)
