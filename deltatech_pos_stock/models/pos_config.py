from collections import defaultdict

from odoo import fields, models
from odoo.exceptions import AccessError


class PosConfig(models.Model):
    _inherit = "pos.config"

    display_stock = fields.Boolean(string="Display Stock in POS", default=True)
    display_price = fields.Boolean(string="Display Price in POS badge", default=True)
    stock_badge_quantity = fields.Selection(
        [("on_hand", "On hand"), ("available", "Available")],
        string="Quantity on the badge",
        default="on_hand",
        required=True,
        help="On hand shows the physical stock. Available subtracts what is already "
        "reserved for orders that have not left the warehouse yet, which is what you "
        "want when the picking is validated by the warehouse rather than at the till.",
    )
    stock_block = fields.Boolean(
        string="Refuse Payment without Stock",
        help="The server checks the stock in the source location of the register when the payment "
        "is opened and again when it is validated. If a product does not have enough stock, the "
        "payment is refused and the register lists what is missing.",
    )

    def check_pos_stock(self, lines, order_id=False):
        """Return the products of a POS order that do not have enough stock in this register.

        :param lines: list of dicts, one per order line: ``product_id``, ``qty`` (in the unit of
            measure of the product, as on ``pos.order.line``), and optionally
            ``attribute_value_ids`` and ``sale_order_line_id``
        :param order_id: the order, if it is already saved on the server; an order with money
            collected is never refused
        :return: list of dicts ``product_id``, ``name``, ``kits``, ``uom``, ``qty_ordered``,
            ``qty_left``; empty when everything can be sold or when the option is off

        Only the shortages of the given products, in the source location of this register, are
        returned: the caller cannot choose the location or the company.
        """
        self.ensure_one()
        if not self.env.su and not self.env.user.has_group("point_of_sale.group_pos_user"):
            raise AccessError(self.env._("Only Point of Sale users can check the stock of a register."))
        self.check_access("read")
        if not self.stock_block:
            return []
        # The products are searched with the rights of the user; the quantities are read with
        # sudo because a cashier does not necessarily have access to stock.
        products = (
            self.env["product.product"]
            .with_context(active_test=False)
            .search(
                [
                    ("id", "in", [line["product_id"] for line in lines]),
                    *self.env["product.product"]._check_company_domain(self.company_id),
                ]
            )
        )
        config = self.sudo().with_company(self.company_id)
        config = config.with_context(allowed_company_ids=self.company_id.ids)
        location = config._get_pos_stock_location()
        # e.g. a register that sells straight from a supplier location has no stock to check
        if not location or location.should_bypass_reservation():
            return []
        if order_id and config._is_pos_order_charged(order_id):
            return []
        lines = [line for line in lines if line["product_id"] in products._ids]
        return config._get_pos_stock_shortages(lines, location)

    def _is_pos_order_charged(self, order_id):
        """The register may not know it yet: an online payment can arrive after the cashier has
        closed the QR code, and then the server has already saved the order as paid."""
        order = self.env["pos.order"].search([("id", "=", order_id), ("company_id", "=", self.company_id.id)])
        payments = order.payment_ids
        return order.state in ("paid", "done") or bool(
            payments.filtered(
                lambda payment: payment.payment_status == "done"
                or ("online_account_payment_id" in payment._fields and payment.online_account_payment_id)
            )
        )

    def _get_pos_stock_location(self):
        """The location the pickings of this register take the goods from."""
        self.ensure_one()
        return self.picking_type_id.default_location_src_id

    def _get_pos_stock_shortages(self, lines, location):
        self.ensure_one()
        demand, kits = self._get_pos_stock_demand(lines, location)
        products = self.env["product.product"].browse(
            [product.id for product, qty in demand.items() if product.uom_id.compare(qty, 0) > 0]
        )
        if not products:
            return []
        use_free_qty = self.stock_badge_quantity == "available"
        pending = self._get_pos_stock_pending(products, location)
        own_reserved = self._get_pos_stock_own_reservations(lines, location) if use_free_qty else {}
        shortages = []
        for product in products.with_context(location=location.id):
            left = product.free_qty if use_free_qty else product.qty_available
            left += own_reserved.get(product, 0.0) - pending.get(product, 0.0)
            if product.uom_id.compare(demand[product], left) <= 0:
                continue
            shortages.append(
                {
                    "product_id": product.id,
                    "name": product.display_name,
                    "kits": sorted(kits[product]),
                    "uom": product.uom_id.name,
                    "qty_ordered": product.uom_id.round(demand[product]),
                    "qty_left": max(product.uom_id.round(left), 0.0),
                }
            )
        return shortages

    def _get_pos_stock_demand(self, lines, location):
        """What the lines take out of the location, per stored product and in its unit of measure.

        The lines of the same product are added up. A negative line (return, correction) gives
        its quantity back, but only when the returns of this register go to the same location.
        A kit is replaced by its components: these are the ones that leave the stock.
        """
        self.ensure_one()
        return_type = self.picking_type_id.return_picking_type_id
        return_location = return_type.default_location_dest_id if return_type else location
        returns_to_stock = return_location._child_of(location)
        quantities = defaultdict(float)
        for line in self._filter_pos_stock_lines(lines):
            if line["qty"] > 0 or returns_to_stock:
                key = (line["product_id"], tuple(sorted(line.get("attribute_value_ids") or [])))
                quantities[key] += line["qty"]

        demand = defaultdict(float)
        kits = defaultdict(set)
        for (product_id, attribute_value_ids), qty in quantities.items():
            product = self.env["product.product"].browse(product_id)
            if product.type != "consu" or product.uom_id.is_zero(qty):
                continue
            components = self._get_pos_stock_kit_components(product, qty, attribute_value_ids)
            if components is None:
                if product.is_storable:
                    demand[product] += qty
                continue
            for component, component_qty in components:
                if component.is_storable:
                    demand[component] += component_qty
                    if qty > 0:
                        kits[component].add(product.display_name)
        return demand, kits

    def _filter_pos_stock_lines(self, lines):
        """Leave out the lines of repair orders (pos_repair): the repair moves the parts."""
        if "is_repair_line" not in self.env.get("sale.order.line", self)._fields:
            return lines
        sale_line_ids = [line["sale_order_line_id"] for line in lines if line.get("sale_order_line_id")]
        repair_lines = self.env["sale.order.line"].browse(sale_line_ids).exists().filtered("is_repair_line")
        return [line for line in lines if line.get("sale_order_line_id") not in repair_lines._ids]

    def _get_pos_stock_kit_components(self, product, qty, attribute_value_ids):
        """``[(component, quantity in the unit of the component)]``, or None if not a kit.

        Same explosion as `stock.move.action_explode`, when Manufacturing is installed.
        """
        if "mrp.bom" not in self.env:
            return None
        bom = self.env["mrp.bom"]._bom_find(product, company_id=self.company_id.id, bom_type="phantom")[product]
        if not bom:
            return None
        sign = 1 if qty > 0 else -1
        factor = product.uom_id._compute_quantity(abs(qty), bom.product_uom_id) / bom.product_qty
        never_values = (
            self.env["product.template.attribute.value"]
            .browse(attribute_value_ids)
            .exists()
            .filtered(lambda value: value.attribute_id.create_variant == "no_variant")
        )
        _boms, bom_lines = bom.explode(
            product, factor, picking_type=bom.picking_type_id, never_attribute_values=never_values
        )
        return [
            (
                bom_line.product_id,
                sign * bom_line.product_uom_id._compute_quantity(data["qty"], bom_line.product_id.uom_id),
            )
            for bom_line, data in bom_lines
        ]

    def _get_pos_stock_pending(self, products, location):
        """Sold, but still in stock in Odoo.

        With the stock updated at the closing of the session, the paid orders of the open
        sessions have no picking yet, so their quantities are still counted in the location.
        """
        # A busy session has thousands of lines: only read the ones that can take these products
        sold_products = products
        if "mrp.bom" in self.env:
            kit_boms = self.env["mrp.bom"].search(
                [("type", "=", "phantom"), ("company_id", "in", [False, self.company_id.id])]
            )
            sold_products |= kit_boms.product_tmpl_id.product_variant_ids
        order_lines = self.env["pos.order.line"].search(
            [
                ("product_id", "in", sold_products.ids),
                ("order_id.company_id", "=", self.company_id.id),
                ("order_id.state", "in", ["paid", "done"]),
                ("order_id.session_id.state", "!=", "closed"),
                ("order_id.session_id.update_stock_at_closing", "=", True),
                ("order_id.config_id.picking_type_id.default_location_src_id", "child_of", location.id),
                ("order_id.shipping_date", "=", False),
                ("order_id.picking_ids", "=", False),
            ]
        )
        pending = defaultdict(float)
        for config, config_lines in order_lines.grouped(lambda line: line.order_id.config_id).items():
            lines = [config._prepare_pos_stock_line(line) for line in config_lines]
            demand, _kits = config._get_pos_stock_demand(lines, location)
            for product in products:
                pending[product] += demand.get(product, 0.0)
        return pending

    def _prepare_pos_stock_line(self, line):
        return {
            "product_id": line.product_id.id,
            "qty": line.qty,
            "attribute_value_ids": line.attribute_value_ids.ids,
            "sale_order_line_id": line.sale_order_line_id.id if "sale_order_line_id" in line._fields else False,
        }

    def _get_pos_stock_own_reservations(self, lines, location):
        """Reserved for the very sales orders settled by these lines (pos_sale).

        `pos_sale` releases that reservation when the POS order is paid, so it must not count
        as stock kept for somebody else.
        """
        reserved = defaultdict(float)
        sale_line_ids = [line["sale_order_line_id"] for line in lines if line.get("sale_order_line_id")]
        if not sale_line_ids or "sale_order_line_id" not in self.env["pos.order.line"]._fields:
            return reserved
        move_lines = self.env["stock.move.line"].search(
            [
                ("move_id.sale_line_id", "in", sale_line_ids),
                ("company_id", "=", self.company_id.id),
                ("state", "not in", ["done", "cancel"]),
                ("location_id", "child_of", location.id),
            ]
        )
        for move_line in move_lines:
            reserved[move_line.product_id] += move_line.quantity_product_uom
        return reserved
