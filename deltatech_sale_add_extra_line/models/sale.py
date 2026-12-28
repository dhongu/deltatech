# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details


import uuid

from odoo import api, fields, models
from odoo.tools import float_compare, float_round


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # own name: `deltatech_sale_pallet` also reacts to `order_line`, and with the same
    # method name the last module loaded silently replaced the other one
    @api.onchange("order_line")
    def _onchange_order_line_extra_product(self):
        """Update the extra lines in the backend form."""
        lines = self.order_line
        if self.state == "sale":
            # a line confirmed without an extra line stays without one, whatever its product
            # requires now: only the lines added or changed since then can get an extra line
            lines = lines.filtered(
                lambda li: not li._origin or li._origin.product_id != li.product_id or li._get_extra_line()
            )
        lines.with_context(backend=True).check_extra_product()

    def _update_order_line_info(self, product, quantity, uom, child_field, **kwargs):
        """Update the extra lines from the product catalog, which does not run the onchange."""
        previous_lines = self.order_line
        result = super()._update_order_line_info(product, quantity, uom, child_field, **kwargs)
        lines = self.order_line.filtered(lambda li: li.product_id == product and not li.is_extra_line)
        if self.state == "sale":
            # same rule as in the form, see `_onchange_order_line_extra_product`
            lines = lines.filtered(lambda li: li not in previous_lines or li._get_extra_line())
        if not lines:
            return result
        lines_before_sync = self.order_line
        lines.check_extra_product()
        for extra_line in self.order_line - lines_before_sync:
            # the catalog inserts the product at the end of a section: without making room
            # for it, the extra line would be displayed in the next section
            for line in self.order_line - extra_line:
                if line.sequence >= extra_line.sequence:
                    line.sequence += 1
        if quantity and len(lines) == 1 and "price" in result:
            # a module may change the price of the main line together with its extra line
            result["price"] = lines._get_catalog_unit_price(parent_record=self, **kwargs)
        return result

    def _verify_cart_after_update(self):
        # În Odoo 19 API-ul website_sale a fost refactorizat: `_cart_update` nu mai
        # există. Hook-ul `_verify_cart_after_update` este apelat după `_cart_add` și
        # după `_cart_update_line_quantity`, deci e locul în care coșul din magazinul
        # online primește linia suplimentară.
        # Hook-ul nu primește linia atinsă, așa că se resincronizează toate liniile
        # comenzii — echivalentul ramurii „seems like delete" din vechiul `_cart_update`.
        # Liniile șterse din coș (cantitate 0) nu mai apar aici, iar linia extra a fost
        # deja ștearsă împreună cu linia principală de `SaleOrderLine.unlink`.
        # Se rulează înaintea super() ca prețul livrării și `cart_quantity` din sesiune,
        # calculate acolo, să țină cont de liniile suplimentare.
        # Fără `backend=True` în context, liniile extra se creează prin `create()`, deci
        # există în bază imediat după actualizarea coșului.
        self.order_line.check_extra_product()
        return super()._verify_cart_after_update()

    def _compute_cart_info(self):
        """The protected extra lines are displayed in the cart, but not counted as articles."""
        res = super()._compute_cart_info()
        for order in self:
            protected_lines = order.website_order_line.filtered(lambda li: li._is_protected_extra_line())
            order.cart_quantity -= int(sum(protected_lines.mapped("product_uom_qty")))
        return res

    def _compute_amount_total_without_delivery(self):
        """Leave the protected extra lines out of the amount compared with the shipping thresholds.

        Only for `delivery.carrier`, which asks for it in the context: the express checkout
        charges the customer the amount returned here, deposits included.
        """
        amount = super()._compute_amount_total_without_delivery()
        if self.env.context.get("exclude_protected_extra_lines"):
            protected_lines = self.order_line.filtered(lambda li: li._is_protected_extra_line())
            amount -= sum(protected_lines.mapped("price_total"))
        return amount


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    line_uuid = fields.Char()
    is_extra_line = fields.Boolean(
        help="Technical field: the line was generated as the extra line of the main line "
        "sharing its UUID. It is removed or replaced together with that main line.",
    )
    extra_price_computed = fields.Float(
        digits="Product Price",
        copy=False,
        help="Technical field: last unit price computed for this extra line. "
        "A unit price that differs from it was set by the user and is kept as is.",
    )
    extra_qty_multiplier = fields.Float(
        help="Technical field: on an extra line, the extra quantity for one unit of the main product, "
        "as set on the product when the line was last computed. A confirmed order keeps it.",
    )
    extra_source_product_id = fields.Many2one(
        "product.product",
        help="Technical field: on an extra line, the main product it was generated for.",
    )
    extra_main_line_id = fields.Many2one(
        "sale.order.line",
        compute="_compute_extra_main_line_id",
        store=True,
        index="btree_not_null",
        help="Technical field: on an extra line, the main line that generated it.",
    )
    # an extra line reads these quantities from its main line, a line of the same model
    qty_delivered = fields.Float(recursive=True)
    qty_to_invoice = fields.Float(recursive=True)
    qty_delivered_method = fields.Selection(
        selection_add=[("extra_line", "Main Line")],
        ondelete={"extra_line": lambda lines: lines.write({"qty_delivered_method": "manual"})},
    )

    @api.depends("is_extra_line", "line_uuid", "order_id.order_line.line_uuid")
    def _compute_extra_main_line_id(self):
        for line in self:
            main_line = self.browse()
            if line.is_extra_line and line.line_uuid:
                main_line = line.order_id.order_line.filtered(
                    lambda li, line_uuid=line.line_uuid: not li.is_extra_line and li.line_uuid == line_uuid
                )[:1]
            line.extra_main_line_id = main_line

    def _is_extra_line_following_main(self):
        """Tell whether the delivered and invoiced quantities of this extra line follow its main line.

        True for a service extra line (a fee, a deposit, a stamp): it has no delivery of its
        own, so it is delivered and invoiced together with the product of the main line. An
        extra line with goods keeps its own deliveries.
        """
        self.ensure_one()
        return self.is_extra_line and self.product_id.type == "service"

    def _get_extra_line_qty(self, qty):
        """Return the quantity of the extra line for ``qty`` of this main line.

        The quantity of the main line is converted into the unit of measure of its product
        (20 boxes of 12 are 240 units), then multiplied by the extra quantity of the product -
        on a confirmed order, by the one agreed at confirmation.
        """
        self.ensure_one()
        if self.product_uom_id and self.product_id and self.product_uom_id != self.product_id.uom_id:
            qty = self.product_uom_id._compute_quantity(qty, self.product_id.uom_id, round=False)
        digits = self.env["decimal.precision"].precision_get("Product Unit")
        multiplier = 0.0
        if self.order_id.state == "sale":
            multiplier = self._get_extra_line()[:1].extra_qty_multiplier
        return float_round(qty * (multiplier or self.product_id.extra_qty or 1.0), precision_digits=digits)

    def _is_protected_extra_line(self):
        """Tell whether this line is a protected extra line: a fixed amount that is not part of the price.

        ``False`` by default. A module returns ``True`` for the lines that carry, for example,
        a packaging deposit. Such a line takes the price of its product, without price list,
        percent or order discount, does not count for the free shipping threshold, and cannot
        be changed on its own in the eCommerce cart.
        """
        self.ensure_one()
        return False

    @api.depends("is_extra_line")
    def _compute_pricelist_item_id(self):
        # without a rule, the standard computation gives the price of the product, in the
        # currency and unit of measure of the order, and no discount
        protected_lines = self.filtered(lambda li: li._is_protected_extra_line())
        protected_lines.pricelist_item_id = False
        return super(SaleOrderLine, self - protected_lines)._compute_pricelist_item_id()

    def _is_sellable(self):
        # no link to the product and no quantity buttons in the cart
        return super()._is_sellable() and not self._is_protected_extra_line()

    def _is_reorder_allowed(self):
        # it comes back together with its main line
        return super()._is_reorder_allowed() and not self._is_protected_extra_line()

    @api.depends("is_extra_line")
    def _compute_qty_delivered_method(self):
        res = super()._compute_qty_delivered_method()
        for line in self:
            if line._is_extra_line_following_main():
                line.qty_delivered_method = "extra_line"
        return res

    @api.depends(
        "extra_main_line_id.qty_delivered",
        "extra_main_line_id.product_uom_id",
        "extra_main_line_id.product_id",
    )
    def _compute_qty_delivered(self):
        return super()._compute_qty_delivered()

    def _prepare_qty_delivered(self):
        delivered_qties = super()._prepare_qty_delivered()
        for line in self:
            if line.qty_delivered_method == "extra_line" and line.extra_main_line_id:
                main_line = line.extra_main_line_id
                delivered_qties[line] = main_line._get_extra_line_qty(main_line.qty_delivered)
        return delivered_qties

    @api.depends("extra_main_line_id.qty_to_invoice", "extra_main_line_id.qty_invoiced")
    def _compute_qty_to_invoice(self):
        res = super()._compute_qty_to_invoice()
        # whatever its own invoicing policy, the extra line is invoiced together with its
        # main line: as much as the main line has invoiced and has still to invoice
        for line in self:
            if line.state != "sale" or line.qty_delivered_method != "extra_line" or not line.extra_main_line_id:
                continue
            main_line = line.extra_main_line_id
            target_qty = main_line._get_extra_line_qty(main_line.qty_invoiced + main_line.qty_to_invoice)
            line.qty_to_invoice = target_qty - line.qty_invoiced
        return res

    def _get_extra_product(self):
        """Return the product the extra line of this line must carry.

        By default the one set on the product itself, but a module can decide it
        from the line instead - the extra product then no longer has to be filled
        in on every product for the line to appear.
        """
        self.ensure_one()
        return self.product_id.extra_product_id

    def _get_extra_price_unit(self):
        """Return the unit price of the extra line of this main line.

        By default the percent of the main line price set on the product; ``None``
        keeps the standard price of the extra product. A module can decide the price from
        the line instead, together with ``_get_extra_product`` - for example a fixed
        amount that differs for each main product. The percent does not apply to a protected
        extra line, which is a fixed amount.
        """
        self.ensure_one()
        if self.product_id.extra_percent and not any(
            line._is_protected_extra_line() for line in self._get_extra_line()
        ):
            # the extra quantity is counted in the unit of the product: so is the price
            price_unit = self.price_unit
            if self.product_uom_id and self.product_id and self.product_uom_id != self.product_id.uom_id:
                price_unit = self.product_uom_id._compute_price(price_unit, self.product_id.uom_id)
            return price_unit * self.product_id.extra_percent / 100.0
        return None

    def _get_extra_line(self):
        """Return the generated extra line paired with this main line, if any."""
        self.ensure_one()
        if self.is_extra_line or not self.line_uuid:
            return self.browse()
        return self.order_id.order_line.filtered(
            lambda li, line_uuid=self.line_uuid, line_id=self.id: li.is_extra_line
            and li.line_uuid == line_uuid
            and li.id != line_id
        )

    def _remove_extra_line(self, extra_line):
        """Drop an extra line that no longer matches its main line.

        A line of a confirmed order cannot be deleted: its quantity becomes 0, and it is
        unpaired from the main line, so that it no longer follows its quantities.
        """
        if self.order_id.state == "sale" and extra_line._origin:
            extra_line.update({"product_uom_qty": 0, "line_uuid": False})
        elif self.env.context.get("backend", False):
            # in the form, the line is taken out of the order and deleted on save
            self.order_id.order_line -= extra_line
        else:
            extra_line.unlink()

    def unlink(self):
        # the pair is found through the flag, not through the current configuration of the
        # product: the main line may have changed product or the product its extra product.
        # On save, the form may send a delete for an extra line already deleted with its
        # main line, hence `exists()`
        lines = self.exists()
        extra_lines = self.browse()
        for line in lines:
            extra_lines |= line._get_extra_line()
        extra_lines -= lines
        if extra_lines:
            extra_lines.unlink()
        return super(SaleOrderLine, lines).unlink()

    def _has_manual_price(self):
        """Tell whether the unit price of this extra line was set by the user.

        The price is considered manual when it matches neither what this module
        computed last (``extra_price_computed``) nor what the standard price
        computation wrote (``technical_price_unit``, kept equal to ``price_unit``
        by ``_reset_price_unit``, so a pricelist recomputation is not mistaken
        for a manual price).
        """
        self.ensure_one()
        # `currency_id` can be False on NewId records
        currency = self.currency_id or self.company_id.currency_id or self.env.company.currency_id
        return bool(
            currency.compare_amounts(self.extra_price_computed, self.price_unit)
            and currency.compare_amounts(self.technical_price_unit, self.price_unit)
        )

    def check_extra_product(self):
        # an extra line does not get an extra line of its own; filtered upfront, as the
        # loop may delete extra lines that are still in `self`
        digits = self.env["decimal.precision"].precision_get("Product Unit")
        for line in self.filtered(lambda li: not li.is_extra_line):
            extra_product = line._get_extra_product()
            extra_line_id = line._get_extra_line()
            # a confirmed order keeps the extra product and the multiplier agreed, until the
            # product of the main line itself is changed
            keep_agreed = (
                line.order_id.state == "sale"
                and extra_line_id
                and extra_line_id.extra_source_product_id in (self.env["product.product"], line.product_id)
            )
            if extra_line_id and extra_line_id.product_id != extra_product and not keep_agreed:
                # the main line changed product (or its product changed extra product):
                # the old extra line goes, and the right one is generated below, with the
                # computed price - a manual price belonged to the old extra product
                line._remove_extra_line(extra_line_id)
                extra_line_id = self.browse()
            if not extra_line_id and not extra_product:
                continue
            new_line = not extra_line_id
            if not keep_agreed:
                source_values = {
                    "extra_qty_multiplier": line.product_id.extra_qty or 1.0,
                    "extra_source_product_id": line.product_id.id,
                }
            if new_line:
                new_uuid = str(uuid.uuid4())
                # no `state` here: it is the one of the order, and a line with another state
                # on a confirmed order would be neither delivered nor invoiced
                values = {
                    "product_uom_qty": line._get_extra_line_qty(line.product_uom_qty),
                    "product_id": extra_product.id,
                    "order_id": line.order_id.id,
                    "sequence": line.sequence + 1,
                    "line_uuid": new_uuid,
                    "is_extra_line": True,
                    **source_values,
                }
                backend = self.env.context.get("backend", False)
                if backend:
                    extra_line_id = line.order_id.order_line.new(values)
                else:
                    extra_line_id = line.order_id.order_line.create(values)
                line.line_uuid = new_uuid
            elif not keep_agreed:
                extra_line_id.update(source_values)

            # the multiplier of a line confirmed before it was recorded may be unknown (see
            # the migration to 20.0.1.8.0): its quantity is then left as it is
            if not keep_agreed or extra_line_id.extra_qty_multiplier:
                product_uom_qty = line._get_extra_line_qty(line.product_uom_qty)
                if float_compare(extra_line_id.product_uom_qty, product_uom_qty, precision_digits=digits):
                    extra_line_id.product_uom_qty = product_uom_qty
            if extra_line_id.product_id != extra_product:
                # agreed extra product, no longer the one set on the product: the price
                # settings of the product are not about it anymore
                continue
            # a price typed in on the extra line wins over the computed one, until the
            # extra line is deleted (it is then regenerated with the computed price)
            if not new_line and extra_line_id._has_manual_price():
                continue
            price_unit = line._get_extra_price_unit()
            if price_unit is None:
                # no price decided (no percent): the standard price computation applies,
                # so the extra line gets the price of its own product in the pricelist,
                # currency and unit of measure of the order
                continue
            # keep track of the price we set, so that a later manual change is recognized.
            # The price comes from the configuration of the product, not from the seller:
            # the below-cost check (deltatech_sale_margin) stays for a price typed in
            extra_line_id.with_context(ignore_price_check=True).update(
                {"price_unit": price_unit, "extra_price_computed": price_unit}
            )
