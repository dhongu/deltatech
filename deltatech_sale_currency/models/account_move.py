# © 2025 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, format_date, formatLang


class AccountMove(models.Model):
    _inherit = "account.move"

    sale_source_currency_id = fields.Many2one(
        "res.currency",
        string="Sale Order Currency",
        compute="_compute_sale_source_currency_id",
        help="Currency of the sales orders invoiced here, when it is a single one and differs from the invoice "
        "currency.",
    )
    sale_customer_rate = fields.Float(
        string="Customer Rate",
        digits=(12, 6),
        copy=False,
        help="Exchange rate used for the order prices: invoice currency for 1 unit of the order currency "
        "(e.g. 5.1 RON for 1 EUR). Filled in with the Odoo rate of the invoice date; type another rate "
        "(e.g. the one agreed with the customer) after setting the invoice date.",
    )
    sale_odoo_rate = fields.Float(
        string="Odoo Sale Rate",
        digits=(12, 6),
        copy=False,
        help="Last rate filled in automatically in Customer Rate; a different Customer Rate was typed by hand.",
    )

    @api.depends("currency_id", "invoice_line_ids.sale_line_ids.currency_id")
    def _compute_sale_source_currency_id(self):
        for move in self:
            currencies = move.invoice_line_ids.sale_line_ids.currency_id
            if move.is_sale_document() and len(currencies) == 1 and currencies != move.currency_id:
                move.sale_source_currency_id = currencies
            else:
                move.sale_source_currency_id = False

    @api.constrains("sale_customer_rate")
    def _check_sale_customer_rate(self):
        for move in self:
            if move.sale_customer_rate < 0:
                raise ValidationError(self.env._("The customer rate cannot be negative."))

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        for move in moves.filtered(lambda m: m.state == "draft" and not m.sale_customer_rate):
            if move.sale_source_currency_id:
                move._sale_customer_rate_refresh()
                move._sale_currency_reset_prices(only_other_currency=True)
        return moves

    def _get_sale_currency_date(self):
        return self.invoice_date or self.date or fields.Date.context_today(self)

    def _get_sale_odoo_rate(self):
        """Odoo rate of the invoice date: invoice currency for 1 unit of the order currency.

        Override it for another default rate (e.g. the one in the customer contract).
        """
        self.ensure_one()
        source = self.sale_source_currency_id
        if not source:
            return 0.0
        return source._get_conversion_rate(source, self.currency_id, self.company_id, self._get_sale_currency_date())

    def _sale_customer_rate_refresh(self):
        """Put the Odoo rate of the invoice date in Customer Rate.

        Returns the rate typed by hand that was replaced, or None.
        """
        self.ensure_one()
        typed = None
        if (
            self.sale_customer_rate
            and self.sale_odoo_rate
            and float_compare(self.sale_customer_rate, self.sale_odoo_rate, precision_digits=6)
        ):
            typed = self.sale_customer_rate
        rate = self._get_sale_odoo_rate()
        self.sale_customer_rate = rate
        self.sale_odoo_rate = rate
        return typed

    def _get_sale_customer_rate(self, order_currency):
        """Customer rate to apply to order lines in ``order_currency``, or None."""
        self.ensure_one()
        if self.sale_customer_rate > 0 and order_currency and order_currency != self.currency_id:
            currencies = self.invoice_line_ids.sale_line_ids.currency_id
            if not currencies or currencies == order_currency:
                return self.sale_customer_rate
        return None

    def _sale_currency_reset_prices(self, only_other_currency):
        """Price of the invoice lines coming from sales orders, from the order price.

        The order price is brought to the invoice line unit of measure, then to the invoice currency at
        the customer rate (or the Odoo rate of the invoice date).
        """
        date = self._get_sale_currency_date()
        for line in self.invoice_line_ids:
            sale_lines = line.sale_line_ids
            if line.display_type != "product" or not sale_lines:
                continue
            from_currency = sale_lines.currency_id
            if len(from_currency) > 1:
                raise UserError(self.env._("You cannot have multiple currencies in the same invoice line."))
            if only_other_currency and from_currency == self.currency_id:
                continue
            sale_line = sale_lines[0]
            price_unit = sale_line.price_unit
            # the sale price is expressed in the sale line UoM; bring it into the invoice line UoM
            # before the currency conversion
            if sale_line.product_uom_id and line.product_uom_id:
                price_unit = sale_line.product_uom_id._compute_price(price_unit, line.product_uom_id)
            if from_currency != self.currency_id:
                rate = self._get_sale_customer_rate(from_currency)
                if rate:
                    price_unit = price_unit * rate
                else:
                    price_unit = from_currency._convert(
                        price_unit, self.currency_id, self.company_id, date, round=False
                    )
            line.price_unit = price_unit

    @api.onchange("invoice_date", "currency_id")
    def _onchange_invoice_date(self):
        if not self.is_sale_document():
            return None
        typed = None
        if self.sale_source_currency_id:
            typed = self._sale_customer_rate_refresh()
        self._sale_currency_reset_prices(only_other_currency=False)
        if typed:
            return {
                "warning": {
                    "title": self.env._("Customer rate replaced"),
                    "message": self.env._(
                        "The customer rate %(typed)s was replaced with the rate of %(date)s: %(rate)s "
                        "%(currency)s for 1 %(order_currency)s. If another rate applies, type it again.",
                        typed=formatLang(self.env, typed, digits=4),
                        date=format_date(self.env, self._get_sale_currency_date()),
                        rate=formatLang(self.env, self.sale_customer_rate, digits=4),
                        currency=self.currency_id.name,
                        order_currency=self.sale_source_currency_id.name,
                    ),
                }
            }
        return None

    @api.onchange("sale_customer_rate")
    def _onchange_sale_customer_rate(self):
        if not self.is_sale_document():
            return
        if not self.sale_customer_rate and self.sale_source_currency_id:
            self._sale_customer_rate_refresh()
        self._sale_currency_reset_prices(only_other_currency=True)
