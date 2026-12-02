# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.fields import Domain


class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_ready = fields.Boolean(
        string="Is ready",
        compute="_compute_is_ready",
        store=True,
        search="_search_is_ready",
    )

    @api.depends(
        "state",
        "invoice_status",
        "picking_policy",
        "order_line.product_id.qty_available",
        "order_line.product_id.outgoing_qty",
        "order_line.qty_to_deliver",
        "order_line.product_uom_id",
        "picking_ids.state",
        "picking_ids.move_ids.quantity",
        "picking_ids.move_ids.product_uom_qty",
    )
    def _compute_is_ready(self):
        for order in self:
            is_ready = order.state in [
                "draft",
                "sent",
                "sale",
            ] and order.invoice_status not in ["invoiced"]
            if is_ready and order.state in ("draft", "sent"):
                is_ready = order._is_quotation_stock_ready()

            if is_ready and order.state not in ["draft", "sent"]:
                # verific daca comanzile de livrare au stocul rezervat
                if order.picking_policy == "direct":
                    is_ready = False
                    for picking in order.picking_ids:
                        for move in picking.move_ids:
                            is_ready = is_ready or move.quantity > 0
                else:
                    for picking in order.picking_ids:
                        if picking.state in ["done"]:
                            continue
                        for move in picking.move_ids:
                            is_ready = is_ready and (move.quantity == move.product_uom_qty)
            order.is_ready = is_ready

    def _is_quotation_stock_ready(self):
        """Stock check for draft/sent quotations.

        The demand of each line is converted from the sales UoM to the stock UoM
        of the product, and the demand of lines with the same product is
        cumulated, so the same stock is not reused by several lines.
        """
        self.ensure_one()
        results = []
        allocated = {}  # product -> quantity (stock UoM) already used by previous lines
        for line in self.order_line:
            product = line.product_id
            demand = line.qty_to_deliver
            if line.product_uom_id and product and line.product_uom_id != product.uom_id:
                demand = line.product_uom_id._compute_quantity(demand, product.uom_id, round=False)
            available = product.qty_available - product.outgoing_qty - allocated.get(product, 0.0)
            ready = available >= demand
            results.append(ready)
            if ready and demand > 0:
                allocated[product] = allocated.get(product, 0.0) + demand
        if not results:
            return True
        if self.picking_policy == "direct":
            return any(results)
        return all(results)

    @api.model
    def _search_is_ready(self, operator, value):
        # ORM-ul normalizeaza ('is_ready', '=', True) in ('is_ready', 'in', [True]);
        # pentru 'not in' intoarcem NotImplemented si ORM-ul neaga domeniul.
        if operator != "in":
            return NotImplemented
        value = {bool(val) for val in value}
        if value == {True, False}:
            return Domain.TRUE
        if not value:
            return Domain.FALSE
        # comenzi deschise
        orders = self.env["sale.order"].search(
            [
                ("state", "in", ["draft", "sent", "sale"]),
                ("invoice_status", "!=", "invoiced"),
            ]
        )
        ready_orders = self.env["sale.order"]
        for order in orders:
            if order.is_ready:
                ready_orders += order
        if True in value:
            domain = [("id", "in", ready_orders.ids)]
        else:
            domain = [("id", "not in", ready_orders.ids)]
        return domain


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    qty_available_text = fields.Char(string="Available", compute="_compute_qty_available_text")

    @api.onchange("product_id")
    def onchange_product_(self):
        self._compute_qty_available_text()

    def _compute_qty_available_text(self):
        for line in self:
            product = line.product_id
            if line.route_ids:
                location = False
                for pull in line.route_ids.rule_ids:
                    location = pull.location_src_id
                if location:
                    product = line.product_id.with_context(location=location.id)
            qty_available_text = "N/A"

            qty_available, virtual_available = (
                product.qty_available,
                product.virtual_available,
            )
            outgoing_qty, incoming_qty = product.outgoing_qty, product.incoming_qty

            if qty_available or virtual_available or outgoing_qty or incoming_qty:
                qty_available_text = f"{virtual_available} = "
                if qty_available:
                    qty_available_text += f" {qty_available} "
                if outgoing_qty:
                    qty_available_text += f" -{outgoing_qty} "
                if incoming_qty:
                    qty_available_text += f" +{incoming_qty} "

            line.qty_available_text = qty_available_text

    def _compute_qty_at_date(self):
        self = self.with_context(all_warehouses=True)
        return super()._compute_qty_at_date()
