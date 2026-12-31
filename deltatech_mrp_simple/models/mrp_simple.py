# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL


class MRPSimple(models.Model):
    _name = "mrp.simple"
    _description = "MRP Simple"

    name = fields.Char()
    consume_id = fields.Many2one("stock.picking", string="Consume", copy=False)
    receipt_id = fields.Many2one("stock.picking", string="Receipt", copy=False)
    state = fields.Selection([("draft", "Draft"), ("done", "Done")], default="draft")
    product_in_ids = fields.One2many("mrp.simple.line.in", "mrp_simple_id", string="Received products", copy=True)
    product_out_ids = fields.One2many("mrp.simple.line.out", "mrp_simple_id", string="Consumed products", copy=True)

    picking_type_consume = fields.Many2one(
        "stock.picking.type",
        string="Picking type consume",
        required=True,
    )
    picking_type_receipt_production = fields.Many2one(
        "stock.picking.type", string="Picking type receipt", required=True
    )

    date = fields.Date(string="Date", default=fields.Date.today, required=True)

    validation_consume = fields.Boolean()
    validation_receipt = fields.Boolean(default=True)

    sale_order_id = fields.Many2one("sale.order", string="Sale Order", copy=False)
    # advanced simple production
    auto_create_sale = fields.Boolean("Create product & sale", default=False, copy=False)
    partner_id = fields.Many2one("res.partner", string="Client", copy=False)
    final_product_name = fields.Char("Final product name", copy=False)
    final_product_qty = fields.Float(string="Quantity", digits="Product Unit", default=1, copy=False)
    final_product_category = fields.Many2one("product.category", string="Category for final product", copy=False)
    final_product_uom_id = fields.Many2one("uom.uom", "Unit of Measure", copy=False)
    final_product_id = fields.Many2one("product.product", "Final Product", copy=False)

    def _check_can_transfer(self):
        """Confirm only once: the button is hidden after draft, but RPC or a retried request
        would consume and receive the stock a second time.

        Returns True when the confirmation is resumed: the pickings were already created, but the
        consumption was left waiting for the backorder decision, so the receipt was not made yet.
        """
        self.ensure_one()
        # lock the record so that two concurrent confirmations cannot both pass the check
        self.env.cr.execute(SQL("SELECT id FROM mrp_simple WHERE id = %s FOR UPDATE", self.id))
        self.invalidate_recordset(["state", "consume_id", "receipt_id"])
        if self.state == "draft" and self.consume_id and self.receipt_id and self.receipt_id.state != "done":
            return True
        if self.state != "draft" or self.consume_id or self.receipt_id:
            raise UserError(self.env._("The simple production %s is already confirmed.", self.display_name))
        return False

    @api.model
    def _line_base_qty(self, line):
        """Quantity of a line in the unit of measure of its product, the unit of the product costs."""
        product_uom = line.product_id.uom_id
        if not line.product_id or not line.uom_id or line.uom_id == product_uom:
            return line.quantity
        return line.uom_id._compute_quantity(line.quantity, product_uom)

    @api.model
    def _set_done_quantities(self, picking):
        """Done quantity = reserved quantity, expressed in the unit of the move line."""
        for move_line in picking.move_ids.move_line_ids:
            move_line.quantity = move_line.product_id.uom_id._compute_quantity(
                move_line.quantity_product_uom, move_line.uom_id
            )

    def do_transfer(self):
        if self._check_can_transfer():
            return self._validate_transfers(self.consume_id, self.receipt_id)
        picking_type_consume = self.picking_type_consume
        picking_type_receipt_production = self.picking_type_receipt_production

        context = {"default_picking_type_id": picking_type_receipt_production.id}
        picking_in = (
            self.env["stock.picking"]
            .with_context(**context)
            .create(
                {
                    "picking_type_id": picking_type_receipt_production.id,
                    "date_done": self.date,
                }
            )
        )

        context = {"default_picking_type_id": picking_type_consume.id}
        picking_out = (
            self.env["stock.picking"]
            .with_context(**context)
            .create({"picking_type_id": picking_type_consume.id, "date_done": self.date})
        )

        self.create_sale()
        self.create_picking_lines_in(picking_in)
        self.create_picking_lines_out(picking_out)

        # adaugare picking ids in sale order
        if self.sale_order_id:
            self.sale_order_id.update({"simple_mrp_picking_ids": [(4, picking_in.id, False)]})
            self.sale_order_id.update({"simple_mrp_picking_ids": [(4, picking_out.id, False)]})

        self.consume_id = picking_out
        self.receipt_id = picking_in

        return self._validate_transfers(picking_out, picking_in)

    def _validate_transfers(self, picking_out, picking_in):
        """Consume, then receive. Stops, returning the action of Odoo, when a transfer is not
        completed (e.g. the backorder dialog), so that a production is never done without it."""
        self.ensure_one()
        # se face consumul
        if picking_out.move_ids and picking_out.state not in ("done", "cancel"):
            picking_out.action_assign()
            if self.validation_consume:
                if picking_out.state == "assigned":
                    self._set_done_quantities(picking_out)
                result = picking_out.button_validate()
                if isinstance(result, dict):
                    return result

        # se face receptia
        if picking_in.move_ids and picking_in.state not in ("done", "cancel"):
            picking_in.action_assign()
            if self.validation_receipt:
                if picking_in.state == "assigned":
                    self._set_done_quantities(picking_in)
                result = picking_in.button_validate()
                if isinstance(result, dict):
                    return result

        self.write({"state": "done"})
        return self

    def add_picking_line(self, picking, product, quantity, uom, price_unit):
        move = self.env["stock.move"].search(
            [
                ("picking_id", "=", picking.id),
                ("product_id", "=", product.id),
                ("uom_id", "=", uom.id),
            ]
        )
        if move:
            qty = move.product_uom_qty + quantity
            vals = {"product_uom_qty": qty}
            if qty:
                # the merged move keeps the weighted average price of its lines
                vals["price_unit"] = (move.product_uom_qty * move.price_unit + quantity * price_unit) / qty
            move.write(vals)
        else:
            values = {
                "state": "confirmed",
                "product_id": product.id,
                "uom_id": uom.id,
                "product_uom_qty": quantity,
                # 'quantity_done': quantity,  # o fi bine >???
                "picking_id": picking.id,
                "price_unit": price_unit,
                "location_id": picking.picking_type_id.default_location_src_id.id,
                "location_dest_id": picking.picking_type_id.default_location_dest_id.id,
                "picking_type_id": picking.picking_type_id.id,
            }

            move = self.env["stock.move"].create(values)
        return move

    def create_final_product(self):
        if self.final_product_id:
            standard_price, list_price = self.get_final_product_prices()
            self.final_product_id.with_context(disable_auto_svl=True).write(
                {"standard_price": standard_price, "list_price": list_price}
            )
            return self.final_product_id.id
        elif self.final_product_name:
            standard_price, list_price = self.get_final_product_prices()
            vals = {
                "type": "consu",
                "is_storable": True,
                "name": self.final_product_name,
                "categ_id": self.final_product_category.id,
                "standard_price": standard_price,
                "list_price": list_price,
                "uom_id": self.final_product_uom_id.id,
            }
            product = self.env["product.product"].create(vals)
            if hasattr(product, "is_published"):
                product.write({"is_published": False})
            return product.id
        else:
            return False

    def get_final_product_prices(self):
        standard_price = 0.0
        list_price = 0.0
        for line in self.product_out_ids:
            qty = self._line_base_qty(line)
            standard_price += line.product_id.standard_price * qty
            list_price += line.product_id.lst_price * qty
        standard_price = standard_price / self.final_product_qty
        list_price = list_price / self.final_product_qty
        return standard_price, list_price

    def create_sale(self):
        # adaugare picking ids in sale order
        if self.auto_create_sale:
            product_id = self.create_final_product()
            if not product_id:
                raise UserError(self.env._("Error creating final product!"))
            standard_price = 0.0
            for line in self.product_out_ids:
                standard_price += line.value
            standard_price = standard_price / self.final_product_qty
            vals = {
                "mrp_simple_id": self.id,
                "product_id": product_id,
                "quantity": self.final_product_qty,
                "price_unit": standard_price,
                "uom_id": self.final_product_uom_id.id
                if not self.final_product_id
                else self.final_product_id.uom_id.id,
            }
            self.product_in_ids.create(vals)

            vals = {
                "partner_id": self.partner_id.id,
            }
            if self.partner_id.property_payment_term_id:
                vals["payment_term_id"] = self.partner_id.property_payment_term_id.id
            if self.partner_id.property_product_pricelist:
                vals["pricelist_id"] = self.partner_id.property_product_pricelist.id
            sale_order = self.env["sale.order"].create(vals)
            vals = {
                "order_id": sale_order.id,
                "product_id": product_id,
                "product_uom_qty": self.final_product_qty,
                "product_uom_id": self.final_product_uom_id.id
                if not self.final_product_id
                else self.final_product_id.uom_id.id,
            }
            # in 20.0 `name` is only the description; the product name comes from `label`
            product = self.env["product.product"].browse(product_id)
            if self.final_product_name and self.final_product_name != product.name:
                vals["name"] = self.final_product_name
            sale_order.order_line.create(vals)
            self.sale_order_id = sale_order

    def open_consume(self):
        self.ensure_one()
        return {
            "res_id": self.consume_id.id,
            "target": "current",
            "name": self.env._("Consume"),
            "view_type": "form",
            "view_mode": "form",
            "res_model": "stock.picking",
            "view_id": self.env.ref("stock.view_picking_form").id,
            "context": {},
            "type": "ir.actions.act_window",
        }

    def open_receipt(self):
        self.ensure_one()
        return {
            "res_id": self.receipt_id.id,
            "target": "current",
            "name": self.env._("Receipt"),
            "view_type": "form",
            "view_mode": "form",
            "res_model": "stock.picking",
            "view_id": self.env.ref("stock.view_picking_form").id,
            "context": {},
            "type": "ir.actions.act_window",
        }

    def compute_finit_price(self):
        self.ensure_one()
        finit_price = 0.0
        for line in self.product_out_ids:
            finit_price += line.value
        self._allocate_finit_price(finit_price)

    def _allocate_finit_price(self, total_cost):
        """Split the consumed cost over the received products, so that their values add up to it.

        The cost is shared in proportion to the standard value of each received product
        (standard price x quantity); when none of them has a standard price, in proportion
        to the quantity in the product unit. A line with no quantity gets no price.
        """
        lines = self.product_in_ids.filtered(lambda line: line.quantity)
        (self.product_in_ids - lines).price_unit = 0.0
        if not lines:
            return

        def product_qty(line):
            uom = line.uom_id or line.product_id.uom_id
            return uom._compute_quantity(line.quantity, line.product_id.uom_id) if line.product_id else line.quantity

        weights = {line: line.product_id.standard_price * product_qty(line) for line in lines}
        if not any(weights.values()):
            weights = {line: product_qty(line) for line in lines}
        total_weight = sum(weights.values())
        allocated = 0.0
        for index, line in enumerate(lines):
            if index == len(lines) - 1:
                # the last line takes what is left after the rounding of the others
                line.price_unit = (total_cost - allocated) / line.quantity
            else:
                share = weights[line] / total_weight if total_weight else 1.0 / len(lines)
                line.price_unit = total_cost * share / line.quantity
                allocated += line.price_unit * line.quantity

    def create_picking_lines_in(self, picking_in):
        if not self.product_in_ids:
            raise UserError(self.env._("You need at least one final product"))
        for line in self.product_in_ids:
            params = self.env["ir.config_parameter"].sudo()
            allow_zero = params.get_bool("deltatech_mrp_simple.allow_zero_cost")
            if not line.price_unit and not allow_zero:
                raise UserError(self.env._("Price 0 for result product!"))
            if line.product_id.type != "service":
                move = self.add_picking_line(
                    picking=picking_in,
                    product=line.product_id,
                    quantity=line.quantity,
                    uom=line.uom_id,
                    price_unit=line.price_unit,
                )
                # the receipt is valued at the allocated price, see stock.move._get_value_from_production
                move.mrp_simple_id = self

    def create_picking_lines_out(self, picking_out):
        for line in self.product_out_ids:
            if line.product_id.type != "service":
                self.add_picking_line(
                    picking=picking_out,
                    product=line.product_id,
                    quantity=line.quantity,
                    uom=line.uom_id,
                    # the cost is per unit of the product, the move is in the unit of the line
                    price_unit=line.product_id.uom_id._compute_price(
                        line.product_id.standard_price, line.uom_id or line.product_id.uom_id
                    ),
                )

    def add_multiple_lines(self):
        self.ensure_one()
        view = self.env.ref("deltatech_mrp_simple.multi_add_view_form")
        wiz = self.env["add.multi.mrp.lines"].create({"simple_mrp_id": self.id})
        return {
            "name": self.env._("Add lines"),
            "type": "ir.actions.act_window",
            "view_type": "form",
            "view_mode": "form",
            "res_model": "add.multi.mrp.lines",
            "views": [(view.id, "form")],
            "view_id": view.id,
            "target": "new",
            "res_id": wiz.id,
            "context": self.env.context,
        }


class MRPSimpleLineIn(models.Model):
    _name = "mrp.simple.line.in"
    _description = "MRP Simple Line IN"

    mrp_simple_id = fields.Many2one("mrp.simple")
    product_id = fields.Many2one("product.product")
    quantity = fields.Float(string="Quantity", digits="Product Unit", default=1)
    price_unit = fields.Float("Unit Price", digits="Product Price")
    uom_id = fields.Many2one("uom.uom", "Unit of Measure")
    value = fields.Float(compute="_compute_value", string="Value", store=True)

    @api.onchange("product_id")
    def onchange_product_id(self):
        self.uom_id = self.product_id.uom_id

    @api.onchange("quantity")
    def compute_finit_price(self):
        mrpsimple = self.mrp_simple_id
        price = 0.0
        for line in mrpsimple.product_out_ids:
            price += line.product_id.standard_price * mrpsimple._line_base_qty(line)
        mrpsimple._allocate_finit_price(price)

    @api.depends("quantity", "price_unit")
    def _compute_value(self):
        for line in self:
            line.value = line.quantity * line.price_unit


class MRPSimpleLineOut(models.Model):
    _name = "mrp.simple.line.out"
    _description = "MRP Simple Line OUT"

    mrp_simple_id = fields.Many2one("mrp.simple")
    product_id = fields.Many2one("product.product")
    quantity = fields.Float(string="Quantity", digits="Product Unit", default=1)
    price_unit = fields.Float("Unit Price", digits="Product Price")
    uom_id = fields.Many2one("uom.uom", "Unit of Measure")
    stock = fields.Float(related="product_id.qty_available")
    value = fields.Float(compute="_compute_value", string="Value", store=True)

    @api.depends("quantity", "price_unit", "uom_id", "product_id")
    def _compute_value(self):
        # the price is per unit of the product, the quantity may be in another unit
        for line in self:
            line.value = line.mrp_simple_id._line_base_qty(line) * line.price_unit

    @api.onchange("product_id", "quantity")
    def onchange_product_id(self):
        self.uom_id = self.product_id.uom_id
        self.price_unit = self.product_id.standard_price
