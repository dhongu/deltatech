# ©  2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import Command, models
from odoo.tools import float_compare


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def action_confirm(self):
        res = super().action_confirm()
        self.prepare_transfer()
        return res

    def prepare_transfer(self):
        precision = self.env["decimal.precision"].precision_get("Product Unit of Measure")

        for order in self:
            domain = [
                ("id", "!=", order.warehouse_id.id),
                ("company_id", "=", order.company_id.id),
            ]
            warehouse = self.env["stock.warehouse"].search(domain, limit=1)
            if not warehouse:
                continue

            pick_type = warehouse.pick_type_auto_transfer_id or warehouse.int_type_id
            auto_confirm_transfer = self.env.context.get("confirm_transfer", warehouse.auto_confirm_transfer)
            location_source = warehouse.int_type_id.default_location_src_id
            location_dest = order.warehouse_id.int_type_id.default_location_dest_id
            # in 19.0 procurement.group a fost inlocuit de stock.reference:
            # gruparea cu livrarea se face prin referintele de stoc ale comenzii
            if order.warehouse_id.group_transfer_with_delivery:
                reference_ids = order.stock_reference_ids
            else:
                reference_ids = self.env["stock.reference"]

            picking = self.env["stock.picking"]
            # All quantities below are in the product unit (product.uom_id) and are computed once
            # per product, before any transfer move is created (the new moves raise the forecast).
            # The shortage comes from the forecast of the order warehouse: after confirmation it
            # already includes the delivery of this order and the commitments of other orders, so
            # stock reserved for other deliveries is not counted as cover and the quantities of
            # this order are not counted twice. At the source only the free stock can be taken.
            products = order.order_line.product_id.filtered("is_storable")
            dest_products = products.with_context(warehouse_id=order.warehouse_id.id)
            source_products = products.with_context(warehouse_id=warehouse.id)
            shortage = {product.id: max(-product.virtual_available, 0.0) for product in dest_products}
            source_free = {product.id: max(product.free_qty, 0.0) for product in source_products}
            for line in order.order_line:
                product = line.product_id
                if not product.is_storable:
                    continue

                product_uom = product.uom_id
                product_qty = line.product_uom_id._compute_quantity(line.product_uom_qty, product_uom)
                qty = min(product_qty, shortage[product.id], source_free[product.id])
                if float_compare(qty, 0.0, precision_digits=precision) <= 0:
                    continue
                shortage[product.id] -= qty
                source_free[product.id] -= qty

                if not picking:
                    picking = self.env["stock.picking"].create(
                        {
                            "partner_id": order.partner_id.id,
                            "location_id": location_source.id,
                            "location_dest_id": location_dest.id,
                            "picking_type_id": pick_type.id,
                            "origin": order.name,
                        }
                    )

                move_vals = {
                    "state": "confirmed",
                    "product_id": product.id,
                    "picking_id": picking.id,
                    "product_uom": product_uom.id,
                    "product_uom_qty": qty,
                    # stock.move.name a fost eliminat in 19.0;
                    # descrierea se calculeaza din produs (description_picking)
                    "location_id": location_source.id,
                    "location_dest_id": location_dest.id,
                }
                if reference_ids:
                    move_vals["reference_ids"] = [Command.set(reference_ids.ids)]
                self.env["stock.move"].create(move_vals)

            if picking:
                picking.message_post_with_source(
                    "mail.message_origin_link",
                    render_values={"self": picking, "origin": order},
                    subtype_xmlid="mail.mt_note",
                )
                picking.action_assign()

                message = self.env._("Transfer document %s was generated", picking.name)
                order.message_post(body=message)

                # order.picking_ids.message_post(body=message)
                if auto_confirm_transfer:
                    picking.auto_transfer()
