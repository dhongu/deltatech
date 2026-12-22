from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_amount


class InvoiceWizard(models.TransientModel):
    _name = "transfer.product.to.product"
    _description = "Transfer Wizard"

    from_product_id = fields.Many2one("product.product", string="From Product", required=True)
    location_adjustment = fields.Many2one("stock.location", string="Adjustment Location", required=True)
    to_product_id = fields.Many2one("product.product", string="To Product", required=True)
    quantity = fields.Float(string="Quantity", required=True, default=1.0)
    location_id = fields.Many2one("stock.location", string="Adjusting Location", required=True)
    operation_type = fields.Many2one(
        "stock.picking.type", string="Operation Type", domain=[("code", "=", "internal")], required=True
    )
    price_state = fields.Selection(
        [("draft", "draft"), ("equal", "equal"), ("different", "different")], default="draft"
    )
    alert_message = fields.Char()

    @api.onchange("from_product_id", "to_product_id")
    def _onchange_product_id(self):
        if self.from_product_id and self.to_product_id:
            if self.from_product_id.standard_price == self.to_product_id.standard_price:
                self.price_state = "equal"
                self.alert_message = self.env._("The price of the products is the same")
            else:
                currency = self.env.company.currency_id
                self.price_state = "different"
                self.alert_message = self.env._(
                    "Careful! %(from_product)s costs %(from_price)s and %(to_product)s costs %(to_price)s",
                    from_product=self.from_product_id.display_name,
                    from_price=format_amount(self.env, self.from_product_id.standard_price, currency),
                    to_product=self.to_product_id.display_name,
                    to_price=format_amount(self.env, self.to_product_id.standard_price, currency),
                )
        else:
            self.price_state = "draft"
            self.alert_message = ""

    @api.onchange("from_product_id")
    def _onchange_from_product_id(self):
        if self.from_product_id:
            self.location_id = self.from_product_id.property_stock_inventory

    @api.onchange("location_adjustment")
    def _onchange_location_adjustment(self):
        if self.location_adjustment:
            warehouse = self.env["stock.warehouse"].search(
                [("view_location_id", "parent_of", self.location_adjustment.id)], limit=1
            )
            self.operation_type = self._get_internal_picking_type(warehouse)

    def _get_internal_picking_type(self, warehouse):
        # the warehouse's own Internal Transfers type, not the first internal one by sequence (which can be
        # Pick or Pack in multi-step routes); it is archived when Storage Locations is off, but still valid
        # for a one-step move between the stock and the adjustment location
        picking_type = warehouse.with_context(active_test=False).int_type_id
        if not picking_type:
            picking_type = self.env["stock.picking.type"].search(
                [("code", "=", "internal"), ("warehouse_id", "=", warehouse.id)], limit=1
            )
        if not picking_type:
            raise UserError(
                self.env._(
                    "Warehouse %(warehouse)s has no internal operation type. "
                    "Select an operation type of type Internal Transfer.",
                    warehouse=warehouse.display_name,
                )
            )
        return picking_type

    def action_confirm(self):
        self.ensure_one()
        if self.from_product_id == self.to_product_id:
            raise UserError(self.env._("The product to transfer and the replacement product must be different."))
        if self.quantity <= 0:
            raise UserError(self.env._("The quantity must be greater than zero."))
        picking_id = self.env["stock.picking"].create(
            {
                "picking_type_id": self.operation_type.id,
                "location_id": self.location_adjustment.id,
                "location_dest_id": self.location_id.id,
            }
        )
        self.env["stock.move"].create(
            {
                "product_id": self.from_product_id.id,
                "product_uom_qty": self.quantity,
                "product_uom": self.from_product_id.uom_id.id,
                "picking_id": picking_id.id,
                "location_id": self.location_adjustment.id,
                "location_dest_id": self.location_id.id,
            }
        )

        picking_id2 = self.env["stock.picking"].create(
            {
                "picking_type_id": self.operation_type.id,
                "location_id": self.location_id.id,
                "location_dest_id": self.location_adjustment.id,
            }
        )
        self.env["stock.move"].create(
            {
                "product_id": self.to_product_id.id,
                "product_uom_qty": self.quantity,
                "product_uom": self.to_product_id.uom_id.id,
                "picking_id": picking_id2.id,
                "location_id": self.location_id.id,
                "location_dest_id": self.location_adjustment.id,
            }
        )

        # Confirm the pickings to reserve the products
        picking_id.action_confirm()
        picking_id2.action_confirm()
        # confirmation reserves only for "at confirm" operation types; reserve explicitly for
        # manual / by date reservation, otherwise the source leg is validated with zero quantity
        picking_id.action_assign()

        # Validate the source leg first; the replacement leg is validated in stock.picking._action_done
        # for the quantity actually removed, so a pending backorder confirmation is returned to the user
        # instead of completing the replacement alone
        # the link is stored, so the replacement also follows a source validated later, outside the wizard
        picking_id.transfer_target_picking_id = picking_id2
        return picking_id.button_validate()
