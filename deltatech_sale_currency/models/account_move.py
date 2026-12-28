# © 2025 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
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
    sale_currency_date = fields.Date(
        string="Rate Date",
        copy=False,
        help="Date of the rate used for the last conversion of the order prices (the date the tax becomes due).",
    )
    sale_currency_stale = fields.Boolean(compute="_compute_sale_currency_stale")
    sale_source_amount_untaxed = fields.Monetary(
        string="Untaxed Amount in Order Currency",
        currency_field="sale_source_currency_id",
        compute="_compute_sale_source_amounts",
    )
    sale_source_amount_tax = fields.Monetary(
        string="Tax in Order Currency",
        currency_field="sale_source_currency_id",
        compute="_compute_sale_source_amounts",
    )
    sale_source_amount_total = fields.Monetary(
        string="Total in Order Currency",
        currency_field="sale_source_currency_id",
        compute="_compute_sale_source_amounts",
        help="Total of the invoice divided by the Customer Rate. It is informative: the legal amounts are the "
        "ones in the invoice currency.",
    )

    @api.depends("amount_untaxed", "amount_total", "sale_customer_rate", "sale_source_currency_id")
    def _compute_sale_source_amounts(self):
        for move in self:
            source, rate = move.sale_source_currency_id, move.sale_customer_rate
            if source and rate > 0:
                untaxed = source.round(move.amount_untaxed / rate)
                total = source.round(move.amount_total / rate)
            else:
                untaxed = total = 0.0
            move.sale_source_amount_untaxed = untaxed
            move.sale_source_amount_tax = total - untaxed
            move.sale_source_amount_total = total

    def _get_sale_currency_rate_text(self):
        """Rate used for the order prices, e.g. ``1 EUR = 5.0968 RON (10/15/2026)``.

        A rate typed by hand is not the rate of a date, so it is written without one.
        """
        self.ensure_one()
        rate = self.sale_customer_rate
        if not self.sale_source_currency_id or rate <= 0:
            return ""
        text = f"1 {self.sale_source_currency_id.name} = {formatLang(self.env, rate, digits=4 if rate >= 1 else 6)} {self.currency_id.name}"
        typed = float_compare(rate, self.sale_odoo_rate, precision_digits=6)
        if self.sale_currency_date and not typed:
            text += f" ({format_date(self.env, self.sale_currency_date)})"
        return text

    @api.depends("invoice_date", "sale_currency_date", "sale_source_currency_id", "state")
    def _compute_sale_currency_stale(self):
        for move in self:
            move.sale_currency_stale = bool(
                move.state == "draft"
                and move.sale_source_currency_id
                and move.sale_currency_date
                and move.sale_currency_date != move._get_sale_currency_date()
            )

    @api.depends("currency_id", "reversed_entry_id", "invoice_line_ids.sale_line_ids.currency_id")
    def _compute_sale_source_currency_id(self):
        for move in self:
            currencies = move.invoice_line_ids.sale_line_ids.currency_id
            if (
                move.is_sale_document()
                and not move.reversed_entry_id
                and len(currencies) == 1
                and currencies != move.currency_id
            ):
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
        # credit notes keep the prices of the invoice they reverse
        for move in moves.filtered(
            lambda m: m.state == "draft" and not m.sale_customer_rate and not m.reversed_entry_id
        ):
            if move.sale_source_currency_id:
                move._sale_customer_rate_refresh()
                move._sale_currency_reset_prices(only_other_currency=True)
                move._sale_currency_update_adjustments()
        return moves

    def _get_sale_invoice_reference_date(self):
        return self.invoice_date or self.date or fields.Date.context_today(self)

    def _sale_delivery_dates(self):
        """Dates (day) of the completed deliveries of the goods invoiced here.

        Returns None when a goods line has no completed delivery, or when the stock modules are missing.
        """
        self.ensure_one()
        sale_lines = self.invoice_line_ids.sale_line_ids.filtered(
            lambda l: not l.display_type and not l.is_downpayment and l.product_id.type == "consu"
        )
        if not sale_lines or "move_ids" not in sale_lines._fields:
            return None
        dates = set()
        for sale_line in sale_lines:
            moves = sale_line.move_ids.filtered(
                lambda m: m.state == "done" and m.location_dest_id.usage == "customer" and m.date
            )
            if not moves:
                return None
            dates.update(fields.Date.context_today(self, move.date) for move in moves)
        return dates

    def _get_sale_currency_date(self):
        """Date of the exchange rate: the date the tax becomes due (Fiscal Code, art. 282 and 290).

        It is the invoice date, or the delivery date when all the goods were delivered, on one day, before
        the invoice date. Deliveries on different days keep the invoice date (see the chatter note at posting).
        """
        date = self._get_sale_invoice_reference_date()
        delivery_dates = self._sale_delivery_dates()
        if delivery_dates and len(delivery_dates) == 1:
            delivery = next(iter(delivery_dates))
            if delivery <= date:
                return delivery
        return date

    def _sale_currency_max_rate_age(self):
        value = self.env["ir.config_parameter"].sudo().get_str("deltatech_sale_currency.max_rate_age_days")
        return int(value) if value and value.isdigit() else 4

    def _sale_currency_check_rates(self, date):
        """Refuse the posting when a rate is missing for the date, instead of converting at another rate.

        Odoo 20 applies a rate from the day after its date (``res.currency._get_rates``: ``name < date``), like
        the rates of the National Bank of Romania. The age of the rate counts from the first day it applies.
        Without an earlier rate, Odoo falls back on the first later one: that is a missing rate here.
        """
        self.ensure_one()
        company_currency = self.company_id.currency_id
        max_age = self._sale_currency_max_rate_age()
        rates = self.env["res.currency"]._get_rates(self.company_id, date)
        for currency in (self.sale_source_currency_id | self.currency_id) - company_currency:
            rate_date = rates.get(currency.id, (1.0, None))[1]
            if rate_date and rate_date >= date:
                rate_date = None
            if not rate_date or (max_age and (date - rate_date).days - 1 > max_age):
                raise UserError(
                    self.env._(
                        "There is no %(currency)s exchange rate for %(date)s (the latest one is %(last)s). "
                        "Load the rate (a rate applies from the day after its date), then post the invoice again.",
                        currency=currency.name,
                        date=format_date(self.env, date),
                        last=format_date(self.env, rate_date) if rate_date else self.env._("none"),
                    )
                )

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

    def _sale_currency_reset_prices(self, only_other_currency, old_rate=None):
        """Price of the invoice lines coming from sales orders, from the order price.

        The order price is brought to the invoice line unit of measure, then to the invoice currency at
        the customer rate (or the Odoo rate of the invoice date).
        """
        date = self._get_sale_currency_date()
        kept = self.env["account.move.line"]
        for line in self.invoice_line_ids:
            sale_lines = line.sale_line_ids
            if line.display_type != "product" or not sale_lines:
                continue
            if line.is_downpayment and line.quantity < 0:
                # the down payment is reversed at the amount of the down payment invoices, never converted again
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
                if old_rate and float_compare(
                    line.price_unit,
                    price_unit * old_rate,
                    precision_digits=self.env["decimal.precision"].precision_get("Product Price"),
                ):
                    kept |= line  # the price was typed by hand: keep it
                    continue
                rate = self._get_sale_customer_rate(from_currency)
                if rate:
                    price_unit = price_unit * rate
                else:
                    price_unit = from_currency._convert(
                        price_unit, self.currency_id, self.company_id, date, round=False
                    )
            line.price_unit = price_unit
        self.sale_currency_date = date
        return kept

    def _sale_advance_rate(self, advance_move):
        """Rate of a down payment invoice: invoice currency for 1 unit of the order currency."""
        self.ensure_one()
        source = self.sale_source_currency_id
        if advance_move.sale_source_currency_id == source and advance_move.sale_customer_rate > 0:
            return advance_move.sale_customer_rate
        return source._get_conversion_rate(
            source, advance_move.currency_id, advance_move.company_id, advance_move._get_sale_invoice_reference_date()
        )

    def _sale_currency_update_adjustments(self):
        """Base of the delivery covered by a down payment, at the rate of the down payment invoice.

        HG 1/2016, Title VII, point 35 para. (2): the base is EUR of the down payment x down payment rate
        + the rest x rate of the date the tax becomes due. The product lines are converted at the new rate,
        so one adjustment line per down payment invoice and tax adds EUR x (down payment rate - new rate).
        When only a part of the down payment is deducted here, only that part is adjusted.
        """
        self.ensure_one()
        self.invoice_line_ids.filtered("sale_currency_adjustment").unlink()
        source = self.sale_source_currency_id
        if self.state != "draft" or not source:
            return
        reversals = self.invoice_line_ids.filtered(
            lambda l: l.is_downpayment and l.display_type == "product" and l.quantity < 0 and l.sale_line_ids
        )
        product_line = self.invoice_line_ids.filtered(
            lambda l: l.display_type == "product" and l.sale_line_ids and not l.is_downpayment
        )[:1]
        if not reversals or not product_line:
            return
        new_rate = self.sale_customer_rate or self._get_sale_odoo_rate()
        groups = {}
        advance_lines = {}
        for line in reversals.sale_line_ids.invoice_lines:
            advance = line.move_id
            if (
                advance == self
                or advance.state != "posted"
                or advance.move_type not in ("out_invoice", "out_refund")
                or not line.is_downpayment
                or line.quantity < 0
            ):
                continue
            if advance.currency_id != self.currency_id:
                raise UserError(
                    self.env._(
                        "The down payment invoice %(invoice)s is in %(currency)s, but this invoice is in "
                        "%(final)s. Issue both in the same currency.",
                        invoice=advance.name,
                        currency=advance.currency_id.name,
                        final=self.currency_id.name,
                    )
                )
            sign = 1 if advance.move_type == "out_invoice" else -1
            advance_lines.setdefault(line.sale_line_ids[:1], []).append((line, sign * line.price_unit * line.quantity))
        for sale_line, lines in advance_lines.items():
            invoiced = sum(amount for _line, amount in lines)
            if self.currency_id.is_zero(invoiced):
                continue
            deducted = -sum(line.price_unit * line.quantity for line in reversals if sale_line in line.sale_line_ids)
            for line, amount in lines:
                key = (line.move_id, line.tax_ids)
                groups[key] = groups.get(key, 0.0) + amount * deducted / invoiced
        commands = []
        for (advance, taxes), amount in groups.items():
            advance_rate = self._sale_advance_rate(advance)
            if not advance_rate:
                continue
            adjustment = self.currency_id.round(amount - amount / advance_rate * new_rate)
            if self.currency_id.is_zero(adjustment):
                continue
            commands.append(
                Command.create(
                    {
                        "display_type": "product",
                        "name": self.env._(
                            "Base adjustment - part covered by the down payment %(invoice)s at the rate %(rate)s "
                            "(HG 1/2016, point 35 para. (2))",
                            invoice=advance.name,
                            rate=formatLang(self.env, advance_rate, digits=4),
                        ),
                        "quantity": 1,
                        "price_unit": adjustment,
                        "account_id": product_line.account_id.id,
                        "tax_ids": [Command.set(taxes.ids)],
                        "sale_currency_adjustment": True,
                    }
                )
            )
        if commands:
            self.invoice_line_ids = commands

    def _sale_currency_sync_down_payments(self):
        """Drafts made before the rate date was kept: the down payment was converted again, at another rate."""
        self.ensure_one()
        for line in self.invoice_line_ids:
            sale_line = line.sale_line_ids[:1]
            if (
                line.is_downpayment
                and line.quantity < 0
                and "posted" in sale_line.invoice_lines.move_id.mapped("state")
            ):
                line.price_unit = sale_line._get_downpayment_invoiced_amount(self.currency_id) / abs(line.quantity)

    def _sale_currency_before_post(self):
        """Bring the prices to the rate of the date the tax becomes due, as of the posting date."""
        self.ensure_one()
        if not self.invoice_date:
            # like Odoo does at posting: a draft created earlier is dated today, and the rate follows
            self.invoice_date = fields.Date.context_today(self)
        date = self._get_sale_currency_date()
        typed = bool(
            self.sale_customer_rate
            and self.sale_odoo_rate
            and float_compare(self.sale_customer_rate, self.sale_odoo_rate, precision_digits=6)
        )
        if not typed:
            self._sale_currency_check_rates(date)
        if not self.sale_currency_date:
            self._sale_currency_sync_down_payments()
        if date != self.sale_currency_date:
            old_rate, old_date = self.sale_customer_rate, self.sale_currency_date
            if not typed:
                self._sale_customer_rate_refresh()
            kept = self._sale_currency_reset_prices(only_other_currency=True, old_rate=old_rate)
            body = self.env._(
                "Prices converted again at posting: rate %(old)s of %(old_date)s replaced by %(new)s of %(date)s.",
                old=formatLang(self.env, old_rate, digits=4),
                old_date=format_date(self.env, old_date) if old_date else "-",
                new=formatLang(self.env, self.sale_customer_rate, digits=4),
                date=format_date(self.env, date),
            )
            if kept:
                body += " " + self.env._(
                    "Prices typed by hand were kept: %(lines)s.", lines=", ".join(kept.mapped("name"))
                )
            self.message_post(body=body)
        delivery_dates = self._sale_delivery_dates()
        if delivery_dates and len(delivery_dates) > 1:
            self.message_post(
                body=self.env._(
                    "The goods were delivered on different days; the rate of the invoice date was used. "
                    "Check the rate for each delivery."
                )
            )
        self._sale_currency_update_adjustments()

    def _post(self, soft=True):
        for move in self.filtered(
            lambda m: m.state == "draft"
            and m.is_sale_document()
            and m.sale_source_currency_id
            and not m.reversed_entry_id
        ):
            move._sale_currency_before_post()
        return super()._post(soft)

    def action_sale_currency_reprice(self):
        """Button: convert again the prices at the rate of the date the tax becomes due."""
        for move in self.filtered(lambda m: m.state == "draft" and m.sale_source_currency_id):
            typed = move._sale_customer_rate_refresh()
            move._sale_currency_reset_prices(only_other_currency=True)
            move._sale_currency_update_adjustments()
            if typed:
                move.message_post(body=self.env._("Customer rate %(typed)s replaced with the Odoo rate.", typed=typed))

    @api.onchange("invoice_date", "currency_id")
    def _onchange_invoice_date(self):
        if not self.is_sale_document() or self.reversed_entry_id:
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
        if not self.is_sale_document() or self.reversed_entry_id:
            return
        if not self.sale_customer_rate and self.sale_source_currency_id:
            self._sale_customer_rate_refresh()
        self._sale_currency_reset_prices(only_other_currency=True)
