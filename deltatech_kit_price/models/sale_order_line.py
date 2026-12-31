# © 2026 Deltatech
# See README.rst file on the addons root folder for license details


from odoo import models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _compute_purchase_price(self):
        res = super()._compute_purchase_price()
        for line in self:
            if line.product_id.type == "consu" and line.product_id.bom_ids:
                bom_id = line.get_available_phantom_bom_id()
                if bom_id:
                    line._set_kit_purchase_price(bom_id)
        return res

    def _set_kit_purchase_price(self, bom):
        """The cost of the components: of today for what is not delivered, of the delivery for the rest.

        `sale_stock_margin` prices the delivered kits from the moves of the components, but takes
        the cost of the product card of the kit, which nobody maintains, for the quantity still to
        deliver.
        """
        self.ensure_one()
        line = self.with_company(self.company_id)
        product = line.product_id
        product_uom = product.uom_id
        delivered = line.product_uom_id._compute_quantity(line.qty_delivered, product_uom, round=False)
        remaining = line.product_uom_id._compute_quantity(
            max(line.product_uom_qty - line.qty_delivered, 0.0), product_uom, round=False
        )
        done_moves = line.move_ids.browse()
        if line.has_valued_move_ids():
            if not product.categ_id or product.categ_id.property_cost_method == "standard":
                # like `sale_stock_margin`: at standard cost the value of the quotation is kept (it may
                # be typed by hand), except on a line added from the delivery, which has none
                if line.product_uom_qty:
                    return
            elif delivered > 0 and not remaining:
                # entirely delivered: the cost is the one of the delivery
                return
            else:
                done_moves = line.move_ids.filtered(lambda move: move.state == "done")

        # the kits inside the kit are priced from their components too
        nested_boms = self.env["mrp.bom"].union(*(sub_bom for sub_bom, _data in bom.explode(product, 1.0)[0]))
        cost = product._compute_bom_price(bom, boms_to_recompute=nested_boms)
        if delivered > 0 and done_moves:
            delivered_cost = done_moves._get_price_unit_delivery(product=product)
            cost = (delivered * delivered_cost + remaining * cost) / (delivered + remaining)

        cost = product_uom._compute_price(cost, line.product_uom_id)
        self.purchase_price = line._convert_to_sol_currency(cost, product.cost_currency_id)

    def get_available_phantom_bom_id(self):
        """
        Can be inherited by other modules to provide custom logic for finding phantom BOMs.
        :return: The first "phantom" type Bill of Materials (BOM) associated with the product if available,
                 otherwise False.
        :rtype: Union[object, bool]
        """
        self.ensure_one()
        bom_ids = self.product_id.bom_ids.filtered(
            lambda bom: bom.type == "phantom" and bom.product_id == self.product_id
        )
        if not bom_ids:
            bom_ids = self.product_id.bom_ids.filtered(
                lambda bom: bom.type == "phantom"
                and not bom.product_id
                and bom.product_tmpl_id == self.product_id.product_tmpl_id
            )
        if bom_ids:
            return bom_ids[0]
        return False
