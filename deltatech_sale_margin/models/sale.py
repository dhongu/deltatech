# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare
from odoo.tools.safe_eval import safe_eval
from odoo.tools.translate import get_translation

# Line values that only the users allowed to change the price may set
PRICE_FIELDS = ("price_unit", "discount")


class SaleOrder(models.Model):
    _inherit = "sale.order"

    price_warning_message = fields.Char(compute="_compute_price_warning_message")

    can_change_price = fields.Boolean(compute="_compute_can_change_price")

    @api.depends("user_id")
    def _compute_can_change_price(self):
        self.can_change_price = not self.env.user.has_group("deltatech_sale_margin.group_sale_no_change_price")

    @api.depends(
        "state",
        "order_line.margin_below_limit",
        "company_id.sale_margin_check_mode",
    )
    def _compute_price_warning_message(self):
        self.price_warning_message = False
        for order in self.filtered(lambda o: o.state in ["draft", "sent"]):
            company = order.company_id or self.env.company
            if company.sale_margin_check_mode == "off":
                continue
            warning_message = ""
            for line in order.order_line.filtered("margin_below_limit"):
                warning_message += self.env._(
                    "The unit price of product %s is lower than the purchase price. The margin is negative.",
                    line.product_id.display_name,
                )
            if warning_message and company.sale_margin_check_mode == "warn":
                # in "warn" mode nothing is blocked, so the banner has to say so
                # explicitly - otherwise the seller stops at it waiting for a
                # permission that will never be needed
                # spatiul se pune IN AFARA termenului tradus: un msgid care incepe
                # cu spatiu nu se potrivea la incarcarea traducerii, iar banner-ul
                # ieșea bilingv in fata clientului (prins pe captura fisei)
                warning_message += " " + self.env._("The order can still be confirmed.")
            if warning_message:
                order.price_warning_message = warning_message

    @api.depends_context("uid")
    def _compute_extra_total_fields(self):
        """Hide the order margin from the totals for users outside `group_sale_margin`.

        In 19.0 `sale_margin` showed the order margin as a `margin` field under
        `tax_totals` and this module restricted that block to `group_sale_margin`
        in the view. In 20.0 `sale_margin` appends it as a line of the
        `extra_total_fields` JSON instead, so the restriction has to be applied
        on that line.
        """
        super()._compute_extra_total_fields()
        if self.env.user.has_group("deltatech_sale_margin.group_sale_margin"):
            return
        lang = self.env.lang or "en_US"
        for order in self:
            if not order.margin:
                continue
            # same label as `sale_margin.sale_order._compute_extra_total_fields`
            margin_label = get_translation(
                "sale_margin", lang, "Margin (%(percent).0f%%)", {"percent": order.margin_percent * 100}
            )
            groups = order.extra_total_fields or []
            for group in groups:
                group["lines"] = [
                    line
                    for line in group.get("lines", [])
                    if not (line.get("label") == margin_label and line.get("value") == order.margin)
                ]
            order.extra_total_fields = groups

    def _recompute_prices(self):
        # "Update prices" re-applies the pricelist: an automatic repricing, which
        # the users of `group_sale_no_change_price` may run
        return super(SaleOrder, self.with_context(dt_allow_price_change=True))._recompute_prices()

    # la validare se verifica pretul de vanzare
    def action_confirm(self):
        res = super().action_confirm()
        if self.env.context.get("ignore_price_check", False):
            return res
        # daca comanda se face in website se ignora verificarea pretului de cost pentru a face unele promotii
        if self.env.context.get("website_id", False):
            return res
        for order in self.filtered(lambda o: (o.company_id or self.env.company).sale_margin_check_mode == "warn"):
            order._post_margin_warning()
        get_str = self.env["ir.config_parameter"].sudo().get_str
        check_on_validate = safe_eval(get_str("sale.margin_limit_check_validate", "0"))
        if check_on_validate:
            for order in self:
                for line in order.order_line:
                    line.with_context(call_from_action_confirm=True).check_sale_price()
        return res

    def _post_margin_warning(self):
        """Log the below-cost decision once, when the order is confirmed.

        In "warn" mode `check_sale_price` stays silent on purpose: it runs on
        every `write` of a line, so posting from there filled the chatter with
        one message per keystroke on the price and nobody read it any more.
        """
        self.ensure_one()
        lines = self.order_line.filtered("margin_below_limit")
        if not lines:
            return
        details = ""
        for line in lines:
            detail = self.env._(
                "%(product)s - unit price %(price)s %(currency)s, margin %(margin)s%%",
                product=line.product_id.display_name,
                price=round(line.price_reduce_taxexcl, 2),
                currency=line.currency_id.name or "",
                margin=round(line.sudo().margin_percent * 100, 2),
            )
            details += f"<li>{detail}</li>"
        self.message_post(
            body=self.env._(
                "<p><b>Sold below cost - confirmed.</b> The lines below are under "
                "the configured margin limit. The order was NOT blocked; this note "
                "keeps a trace of the decision.</p><ul>%s</ul>",
                details,
            )
        )


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    margin_below_limit = fields.Boolean(
        string="Below cost",
        compute="_compute_margin_below_limit",
        help="The margin of this line is under the configured margin limit.",
    )

    # Not stored: it depends on a company setting and on a system parameter, and
    # storing it would mean recomputing every historical line whenever either of
    # them changes. It is only ever needed on screen.
    #
    # Deliberately a separate compute from the native `margin` / `margin_percent`
    # rather than a groups-restricted field of its own: `margin_below_limit` must
    # stay readable by sellers who are NOT allowed to see the cost, which is the
    # whole point of a warning. A field carrying the figure would leak it.
    @api.depends(
        "price_reduce_taxexcl",
        "purchase_price",
        "product_id",
        "product_uom_id",
        "company_id.sale_margin_check_mode",
    )
    def _compute_margin_below_limit(self):
        get_str = self.env["ir.config_parameter"].sudo().get_str
        margin_limit = safe_eval(get_str("sale.margin_limit", "0"))
        for line in self:
            margin = line._margin_for_check()
            line.margin_below_limit = (
                line._margin_check_mode() != "off" and margin is not None and margin < margin_limit
            )

    def _margin_check_mode(self):
        """Reaction mode of the line's company, resolved defensively.

        During an onchange the line may not have a company yet (`company_id` is
        related to the order). Falling through to a missing company would return
        a falsy mode, which reads as "not block" everywhere below and would
        silently disable the check for every existing customer - a regression
        nobody would notice until a sale below cost went through.
        """
        self.ensure_one()
        company = self.company_id or self.order_id.company_id or self.env.company
        return company.sale_margin_check_mode

    def _margin_for_check(self):
        """Margin percentage of the line, or None when it cannot be compared.

        None means "stay silent": no product, a service, a delivery line, no
        cost at all (the purchase price was never filled in), no price, or units
        that are not comparable.
        """
        self.ensure_one()
        if self.display_type or not self.product_id:
            return None
        if self.product_type == "service" or self.is_delivery:
            return None
        # sudo: the seller may have no access to the cost, only the result of the check is shown
        cost = self.sudo().purchase_price
        price = self.price_reduce_taxexcl
        if cost <= 0 or price <= 0:
            return None
        if not self._margin_uom_comparable():
            return None
        return (price - cost) / price * 100

    def _margin_uom_comparable(self):
        """Are the cost and the price expressed in the same unit?

        `purchase_price` is brought into the line unit by `sale_margin` /
        `sale_stock_margin` through `product_id.uom_id._compute_price(...)`. In
        Odoo 19 that multiplies by the ABSOLUTE factors without checking the
        family - the unit category is gone and the root of the kilogram
        hierarchy is the gram - so converting a cost per Unit into a price per kg
        returns a value 1000 times too high.

        Left unchecked, a product whose `uom_id` is wrong would report EVERY line
        as below cost, and the warning would be dismissed as noise from day one.
        """
        self.ensure_one()
        line_uom = self.product_uom_id or self.product_id.uom_id
        base_uom = self.product_id.uom_id
        if not line_uom or not base_uom:
            return False
        return line_uom._dt_root_uom() == base_uom._dt_root_uom()

    # def get_price_unit_w_taxes(self):
    #     # check if price_unit is with taxes
    #     if not self.display_type:
    #         with_taxes = False
    #         for tax in self.tax_id:
    #             if tax.price_include:
    #                 with_taxes = True
    #         if with_taxes:
    #             if self.product_uom_qty != 0.0:
    #                 price_unit = self.price_unit - self.price_tax / self.product_uom_qty
    #             else:
    #                 price_unit = self.price_unit - self.price_tax
    #         else:
    #             price_unit = self.price_unit
    #         return price_unit
    #     else:
    #         return False

    def change_price_or_product(self, res=None):
        #
        if not res:
            res = {}
        if not res.get("warning", False) and not self.env.context.get("website_id", False):
            # In "warn" mode the signal is the flagged line and the order banner,
            # which appear as soon as the seller leaves the price field. A modal
            # on top of that, on a business where selling below cost is routine,
            # ends up being dismissed reflexively without being read.
            if self._margin_check_mode() != "block":
                return res
            get_str = self.env["ir.config_parameter"].sudo().get_str
            check_on_validate = safe_eval(get_str("sale.margin_limit_check_validate", "0"))
            if check_on_validate:
                return res
            # same unit policy as the flag: a cost converted across unit
            # families is meaningless, see `_margin_uom_comparable`
            if not self._margin_uom_comparable():
                return res
            price_unit = self.price_reduce_taxexcl
            purchase_price = self.sudo().purchase_price
            if price_unit and price_unit < purchase_price and purchase_price > 0:
                warning = {
                    "title": self.env._("Price Error!"),
                    "message": self.env._("Do not sell below the purchase price."),
                }
                res["warning"] = warning
        return res

    @api.onchange("product_id")
    def _onchange_product_id_warning(self):
        # res = super()._onchange_product_id_warning() or {}
        res = self.change_price_or_product()
        return res

    @api.onchange("price_unit")
    def price_unit_change(self):
        res = {}
        res = self.change_price_or_product(res)
        return res

    def _margin_check_fields(self):
        """Fields whose change can bring the line below cost.

        The other writes on a line are bookkeeping of a price already accepted:
        `qty_invoiced` / `invoice_lines` on invoicing, `qty_delivered` on
        delivery, the quantity of a generated line. Checking them blocked the
        invoice or the delivery of a confirmed order because of its price.
        """
        return {"product_id", "product_uom_id", "price_unit", "discount", "tax_ids", "purchase_price"}

    def _price_change_restricted(self):
        """Is the current user barred from changing the price or the discount?

        `group_sale_no_change_price` used to make the fields readonly in the form
        only, so the same user could still change them through RPC or another
        client. Superuser code and the flows that price the line themselves stay
        allowed:

        - `sale_write_from_compute`: the standard price computation (also when a
          module calls `_compute_price_unit()` directly, e.g. repair);
        - `dt_allow_price_change`: "Update prices" (`sale.order._recompute_prices`);
        - `ignore_price_check` / `from_marketplace`: marketplace imports, which
          copy the price of the platform onto the order;
        - `website_id`: the shop prices the cart itself (website requests carry
          it in the context), including the extra lines of
          `deltatech_sale_add_extra_line`, priced as a percent of the main line
          when the cart is updated.
        """
        if self.env.su:
            return False
        context = self.env.context
        if any(
            context.get(key)
            for key in (
                "sale_write_from_compute",
                "dt_allow_price_change",
                "ignore_price_check",
                "from_marketplace",
                "website_id",
            )
        ):
            return False
        return self.env.user.has_group("deltatech_sale_margin.group_sale_no_change_price")

    def _price_change_exempt(self):
        """Lines whose price does not come from the pricelist.

        Notes and sections, down payments, delivery and loyalty reward lines are
        priced by the flows that manage them.
        """
        self.ensure_one()
        return bool(
            self.display_type
            or self.is_downpayment
            or self.is_delivery
            or ("reward_id" in self._fields and self.reward_id)
        )

    def _price_change_expected(self, vals):
        """In-memory line with the price and discount the pricelist gives it,
        after `vals` (without the price fields) is applied."""
        self.ensure_one()
        values = {
            "order_id": self.order_id.id,
            "product_id": self.product_id.id,
            "product_uom_id": self.product_uom_id.id,
            "product_uom_qty": self.product_uom_qty,
            "tax_ids": [(6, 0, self.tax_ids.ids)],
        }
        values.update({k: v for k, v in vals.items() if k in values})
        return self.new(values)

    def _price_changed(self, field_name, value, line):
        if field_name == "price_unit":
            currency = line.currency_id or line.order_id.currency_id or self.env.company.currency_id
            return bool(currency.compare_amounts(value or 0.0, line[field_name]))
        digits = self.env["decimal.precision"].precision_get("Discount")
        return bool(float_compare(value or 0.0, line[field_name], precision_digits=digits))

    def _check_price_change(self, vals):
        """Refuse a price or discount set by hand by a restricted user.

        A value that is unchanged, or equal to the one the pricelist computes
        (sale_edi_ubl and `deltatech_discount_policy` write the computed discount
        outside of a compute), goes through.

        Only `write` is guarded. Creating a line with an explicit price is how
        many server flows run under the current user (RMA handling fee and
        replacement order, EDI / EDInet and Excel imports, expense re-invoicing),
        and the form does not send the readonly price of a new line anyway.
        """
        fields_set = [f for f in PRICE_FIELDS if f in vals]
        if not fields_set or not self._price_change_restricted():
            return
        for line in self:
            if line._price_change_exempt():
                continue
            changed = [f for f in fields_set if self._price_changed(f, vals[f], line)]
            if not changed:
                continue
            expected = line._price_change_expected(vals)
            if any(self._price_changed(f, vals[f], expected) for f in changed):
                raise AccessError(
                    self.env._("You are not allowed to change the price or the discount on sale order lines.")
                )

    def write(self, vals):
        self._check_price_change(vals)
        res = super().write(vals)
        if not self._margin_check_fields().intersection(vals):
            return res
        get_str = self.env["ir.config_parameter"].sudo().get_str
        check_on_validate = safe_eval(get_str("sale.margin_limit_check_validate", "0"))
        if not check_on_validate:
            for line in self.filtered(lambda li: li._margin_check_mode() == "block"):
                line.check_sale_price()
        return res

    def _price_check_lines(self):
        """The lines whose price can be checked now.

        `write` can also run inside the recomputation of the amounts, when a module writes the
        discount or the cost from the price computation. The subtotal is then still the old one,
        and reading `price_reduce_taxexcl` there would store it as old subtotal / new quantity,
        for good. The standard price computation only writes the technical price, which
        `_margin_check_fields` leaves out.
        """
        amounts = [self._fields[name] for name in ("price_subtotal", "price_reduce_taxexcl")]
        return self.filtered(lambda line: not any(self.env.is_protected(field, line) for field in amounts))

    def check_sale_price(self):
        res = {}
        # daca in context este ignore_price_check atunci nu se verifica pretul
        if self.env.context.get("ignore_price_check", False):
            return res
        # "warn" and "off" never raise: the signal is `margin_below_limit` (the
        # flagged line and the order banner) plus a single chatter note posted by
        # `sale.order._post_margin_warning` when the order is confirmed. This
        # method runs on every `write` of a line, so warning from here would
        # either block routine work or flood the chatter.
        if self._margin_check_mode() != "block":
            return res
        # daca comanda se face in website se ignora verificarea pretului de cost pentru a face unele promotii
        if self.env.context.get("website_id", False):
            return res

        get_str = self.env["ir.config_parameter"].sudo().get_str
        margin_limit = safe_eval(get_str("sale.margin_limit", "0"))

        # verificare doar la validare
        check_on_validate = safe_eval(get_str("sale.margin_limit_check_validate", "0"))
        if check_on_validate and not self.env.context.get("call_from_action_confirm", False):
            return res

        check_price_website = safe_eval(get_str("sale.check_price_website", "False"))
        if check_price_website:
            # pentru comenzile din website nu se face verificarea
            domain = [("name", "=", "website_sale"), ("state", "=", "installed")]
            website_sale_module = self.env["ir.module.module"].sudo().search(domain)
            if website_sale_module:
                if self.order_id.website_id:
                    return res

        for line in self._price_check_lines().filtered(lambda li: li.qty_to_deliver):
            if (
                line.display_type in ("line_section", "line_note")
                or line.product_type == "service"
                or line.product_uom_qty < 0
                or line.is_delivery
            ):
                continue

            #
            if line.product_id and line.price_unit == 0:
                # liniile generate de recompense de loialitate au preț 0 intenționat
                if hasattr(line, "reward_id") and line.reward_id:
                    continue
                if not self.env.user.has_group("deltatech_sale_margin.group_sale_below_purchase_price"):
                    raise UserError(self.env._("You can not sell %s without price.", line.product_id.name))
                else:
                    message = self.env._("Sale %s without price.", line.product_id.name)
                    line.order_id.message_post(body=message)
            # Enforcement follows the same unit policy as `margin_below_limit`:
            # when the line unit and the product's base unit are in different
            # families, `purchase_price` is inflated by the native conversion and
            # the line would be blocked while showing no flag.
            if not line._margin_uom_comparable():
                continue
            price_unit = line.price_reduce_taxexcl
            # sudo only for the cost: the groups below are those of the current user
            purchase_price = line.sudo().purchase_price
            if price_unit:
                if price_unit < purchase_price:
                    if not self.env.user.has_group("deltatech_sale_margin.group_sale_below_purchase_price"):
                        raise UserError(
                            self.env._("You can not sell below the purchase price: %s.", line.product_id.name)
                        )
                    else:
                        message = self.env._("Sale %s under the purchase price.", line.product_id.name)
                        line.order_id.message_post(body=message)

                margin = (price_unit - purchase_price) / price_unit * 100
                if margin < margin_limit:
                    if not self.env.user.has_group("deltatech_sale_margin.group_sale_below_margin"):
                        raise UserError(self.env._("You can not sell below margin: %s", line.product_id.name))
                    else:
                        message = self.env._("Sale %s below margin.", line.product_id.name)
                        line.order_id.message_post(body=message)
