# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details


from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.safe_eval import safe_eval


class SaleOrder(models.Model):
    _inherit = "sale.order"

    price_warning_message = fields.Char(compute="_compute_price_warning_message")

    can_change_price = fields.Boolean(compute="_compute_can_change_price")

    @api.depends("user_id")
    def _compute_can_change_price(self):
        self.can_change_price = not self.env.user.has_group("deltatech_sale_margin.group_sale_no_change_price")

    def _compute_price_warning_message(self):
        self.price_warning_message = False
        for order in self.filtered(lambda o: o.state in ["draft", "sent"]):
            warning_message = ""
            for line in order.order_line:
                if line.product_id and line.product_id.is_storable:
                    price_unit = line.price_reduce_taxexcl
                    # sudo: the seller may have no access to the cost, only the warning is shown
                    purchase_price = line.sudo().purchase_price
                    if price_unit and price_unit < purchase_price and purchase_price > 0:
                        warning_message += _(
                            "The unit price of product %s is lower than the purchase price. The margin is negative."
                        ) % (line.product_id.display_name)
            if warning_message:
                order.price_warning_message = warning_message

    # la validare se verifica pretul de vanzare
    def action_confirm(self):
        res = super().action_confirm()
        if self.env.context.get("ignore_price_check", False):
            return res
        # daca comanda se face in website se ignora verificarea pretului de cost pentru a face unele promotii
        if self.env.context.get("website_id", False):
            return res
        get_param = self.env["ir.config_parameter"].sudo().get_param
        check_on_validate = safe_eval(get_param("sale.margin_limit_check_validate", "0"))
        if check_on_validate:
            for order in self:
                for line in order.order_line:
                    line.with_context(call_from_action_confirm=True).check_sale_price()
        return res


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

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

    def change_price_or_product(self, res):
        #
        if not res:
            res = {}
        if not res.get("warning", False) and not self.env.context.get("website_id", False):
            get_param = self.env["ir.config_parameter"].sudo().get_param
            check_on_validate = safe_eval(get_param("sale.margin_limit_check_validate", "0"))
            if check_on_validate:
                return res
            price_unit = self.price_reduce_taxexcl
            purchase_price = self.sudo().purchase_price
            if price_unit and price_unit < purchase_price and purchase_price > 0:
                warning = {
                    "title": _("Price Error!"),
                    "message": _("Do not sell below the purchase price."),
                }
                res["warning"] = warning
        return res

    @api.onchange("product_id")
    def _onchange_product_id_warning(self):
        res = super()._onchange_product_id_warning() or {}
        res = self.change_price_or_product(res)
        return res

    @api.onchange("price_unit")
    def price_unit_change(self):
        res = {}
        res = self.change_price_or_product(res)
        return res

    def write(self, vals):
        res = super().write(vals)
        get_param = self.env["ir.config_parameter"].sudo().get_param
        check_on_validate = safe_eval(get_param("sale.margin_limit_check_validate", "0"))
        if not check_on_validate:
            for line in self:
                line.check_sale_price()
        return res

    def _price_check_lines(self):
        """The lines whose price can be checked now.

        `write` also runs inside the recomputation of the amounts: the price computation writes
        the technical price of the line. The subtotal is then still the old one, and reading
        `price_reduce_taxexcl` there would store it as old subtotal / new quantity, for good. The
        write that started the recomputation does the check, on the final amounts.
        """
        amounts = [self._fields[name] for name in ("price_subtotal", "price_reduce_taxexcl")]
        return self.filtered(lambda line: not any(self.env.is_protected(field, line) for field in amounts))

    def check_sale_price(self):
        res = {}
        # daca in context este ignore_price_check atunci nu se verifica pretul
        if self.env.context.get("ignore_price_check", False):
            return res
        # daca comanda se face in website se ignora verificarea pretului de cost pentru a face unele promotii
        if self.env.context.get("website_id", False):
            return res

        get_param = self.env["ir.config_parameter"].sudo().get_param
        margin_limit = safe_eval(get_param("sale.margin_limit", "0"))

        # verificare doar la validare
        check_on_validate = safe_eval(get_param("sale.margin_limit_check_validate", "0"))
        if check_on_validate and not self.env.context.get("call_from_action_confirm", False):
            return res

        check_price_website = safe_eval(get_param("sale.check_price_website", "False"))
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
                if hasattr(line, "reward_id") and line.reward_id:
                    continue
                if not self.env.user.has_group("deltatech_sale_margin.group_sale_below_purchase_price"):
                    raise UserError(_("You can not sell %s without price.") % line.product_id.name)
                else:
                    message = _("Sale %s without price.") % line.product_id.name
                    line.order_id.message_post(body=message)
            price_unit = line.price_reduce_taxexcl
            # sudo only for the cost: the groups below are those of the current user
            purchase_price = line.sudo().purchase_price
            if price_unit:
                if price_unit < purchase_price:
                    if not self.env.user.has_group("deltatech_sale_margin.group_sale_below_purchase_price"):
                        raise UserError(_(f"You can not sell below the purchase price: {self[0].product_id.name}."))
                    else:
                        message = _("Sale %s under the purchase price.") % line.product_id.name
                        line.order_id.message_post(body=message)

                margin = (price_unit - purchase_price) / price_unit * 100
                if margin < margin_limit:
                    if not self.env.user.has_group("deltatech_sale_margin.group_sale_below_margin"):
                        raise UserError(_("You can not sell below margin: %s") % line.product_id.name)
                    else:
                        message = _("Sale %s below margin.") % line.product_id.name
                        line.order_id.message_post(body=message)
