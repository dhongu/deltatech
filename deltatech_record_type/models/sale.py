from odoo import api, exceptions, fields, models
from odoo.tools.safe_eval import safe_eval


class SaleOrder(models.Model):
    _inherit = "sale.order"

    so_type = fields.Many2one("record.type", string="Order Type", tracking=True)
    show_so_type = fields.Boolean(compute="_compute_show_so_type", store=False)

    def _skip_so_type_check(self):
        # the check applies only to internal users: orders accepted/signed in the portal (portal or public user)
        # and orders confirmed by an online payment are confirmed by Odoo on behalf of the customer
        if self.env.context.get("record_type_payment_confirm"):
            return True
        if self.env.user.share:
            return True
        return self.env.user.has_group("deltatech_record_type.group_confirm_order_without_record_type")

    def action_confirm(self):
        if not self._skip_so_type_check():
            for order in self:
                if hasattr(order, "website_id") and order.website_id:
                    continue
                if order.show_so_type and not order.so_type:
                    raise exceptions.UserError(
                        self.env._("You do not have the rights to confirm an order without specifying an Order Type.")
                    )
        return super().action_confirm()

    def _get_so_type_values(self):
        self.ensure_one()
        return {
            default_value.field_name: safe_eval(default_value.field_value)
            for default_value in self.so_type.default_values_ids
        }

    @api.onchange("so_type")
    def _onchange_so_type(self):
        for field_name, value in self._get_so_type_values().items():
            self[field_name] = value

    def _compute_field_value(self, field):
        # the values of the order type are kept on quotations when the standard recomputes them,
        # e.g. choosing the customer changes the salesperson, the sales team and the warehouse
        res = super()._compute_field_value(field)
        field_names = {f.name for f in self.pool.field_computed.get(field, [field])}
        for order in self:
            if not order.so_type or order.state not in ("draft", "sent"):
                continue
            for field_name, value in order._get_so_type_values().items():
                if field_name in field_names:
                    order[field_name] = value
        return res

    @api.depends("so_type")  # need a depends or it won't trigger the compute on new
    def _compute_show_so_type(self):
        sale_types = self.env["record.type"].search([("model", "=", "sale.order")])
        for record in self:
            if sale_types:
                record.show_so_type = True
            else:
                record.show_so_type = False


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _prepare_procurement_values(self):
        values = super()._prepare_procurement_values()
        if not values.get("route_ids") and self.order_id.so_type.route_ids:
            values["route_ids"] = self.order_id.so_type.route_ids
        return values
