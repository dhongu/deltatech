# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class MrpBom(models.Model):
    _inherit = "mrp.bom"

    def action_vendor_cost(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "deltatech_mrp_bom_vendor_cost.action_mrp_bom_vendor_cost"
        )
        action["context"] = {"default_bom_id": self.id, "dialog_size": "extra-large"}
        return action

    def _get_vendor_cost(self, product, quantity, options=None):
        """Cost of a batch, with the components at the vendor prices for the needed quantities.

        :param product: the variant to produce
        :param quantity: the batch quantity, in the unit of the bill of materials
        :param options: ``date`` of the prices and of the exchange rates, ``subassembly_mode``
        :return: dict with the cost ``lines``, the ``byproducts`` share and the ``total``
        """
        self.ensure_one()
        company = self.company_id or self.env.company
        bom = self.with_company(company)
        options = {"date": fields.Date.context_today(self), "subassembly_mode": "bom", **(options or {})}
        needs, lines = {}, []
        if quantity > 0:
            bom._collect_vendor_cost(product.with_company(company), quantity, 1.0, options, needs, lines)
        # a component used several times is bought once: the price break is reached by the total quantity
        lines = [bom._get_vendor_cost_line(need, options) for need in needs.values()] + lines
        byproducts = sum(line["cost"] * (1 - line.pop("share")) for line in lines)
        return {
            "lines": lines,
            "byproducts": byproducts,
            "total": sum(line["cost"] for line in lines) - byproducts,
        }

    def _collect_vendor_cost(self, product, quantity, share, options, needs, lines):
        """Fill the quantities to buy (``needs``) and the other costs (``lines``), including the subassemblies.

        ``share`` is the part of the cost that stays on the product, without the by-products.
        """
        self.ensure_one()
        byproducts = self.byproduct_ids.filtered(lambda line: not line._skip_byproduct_line(product))
        share *= 1 - sum(byproducts.mapped("cost_share")) / 100

        for operation in self.operation_ids:
            if not operation._skip_operation_line(product):
                operation = operation.with_context(product=product, quantity=quantity)
                name = f"{operation.name} - {operation.workcenter_id.name}"
                lines.append({"line_type": "operation", "name": name, "cost": operation.cost, "share": share})
        for name, amount in self._get_vendor_cost_extra(product, quantity, options):
            lines.append({"line_type": "other", "name": name, "cost": amount, "share": share})

        if self.type == "subcontract":
            self._add_vendor_cost_need(needs, product, quantity, self.uom_id, share, subcontract_bom=self)
        for line in self.bom_line_ids:
            if line._skip_bom_line(product):
                continue
            component = line.product_id
            line_quantity = quantity / self.product_qty * line.product_qty
            component_bom = self._get_vendor_cost_component_bom(component, options)
            if component_bom:
                bom_quantity = line.uom_id._compute_quantity(line_quantity, component_bom.uom_id, round=False)
                component_bom._collect_vendor_cost(component, bom_quantity, share, options, needs, lines)
            else:
                self._add_vendor_cost_need(needs, component, line_quantity, line.uom_id, share)

    def _get_vendor_cost_extra(self, product, quantity, options):
        """Hook: list of (name, amount) with other costs of producing the quantity"""
        return []

    def _get_vendor_cost_component_bom(self, component, options):
        """Bill of materials used for the cost of a component, empty when the component is bought"""
        bom = self._bom_find(component, company_id=self.env.company.id)[component]
        # a kit is never bought and the vendor of a subcontracted product is paid only for the service
        if not bom or bom.type in ("phantom", "subcontract") or options["subassembly_mode"] == "bom":
            return bom
        if options["subassembly_mode"] == "vendor" and not component._select_seller(
            quantity=None, date=options["date"]
        ):
            return bom
        return self.browse()

    def _add_vendor_cost_need(self, needs, product, quantity, uom, share, subcontract_bom=False):
        need = needs.setdefault(
            (product, subcontract_bom),
            {"product": product, "subcontract_bom": subcontract_bom, "quantity": 0.0, "kept": 0.0},
        )
        quantity = uom._compute_quantity(quantity, product.uom_id, round=False)
        need["quantity"] += quantity
        need["kept"] += quantity * share

    def _get_vendor_cost_line(self, need, options):
        company = self.env.company
        product, quantity, date = need["product"], need["quantity"], options["date"]
        params = need["subcontract_bom"] and {"subcontractor_ids": need["subcontract_bom"].subcontractor_ids}
        seller = product._select_seller(quantity=quantity, date=date, uom_id=product.uom_id, params=params)
        state = "vendor"
        if not seller:
            state = "below_min"
            seller = product._select_seller(quantity=None, date=date, ordered_by="min_qty", params=params)
        if seller and seller["price_discounted"]:
            unit_cost = seller["currency_id"]._convert(
                seller["price_discounted"], company.currency_id, company, date, round=False
            )
            if not seller["supplierinfo"]:
                # without a vendor pricelist, Odoo uses the last confirmed purchase
                state = "last_purchase"
        else:
            state = "no_price" if seller else "no_vendor"
            # the cost of a subcontracted product includes its components, so it cannot replace the service price
            unit_cost = 0.0 if params else product.standard_price
        return {
            "line_type": "subcontract" if params else "component",
            "name": product.display_name,
            "product_id": product.id,
            "quantity": quantity,
            "uom_id": product.uom_id.id,
            "partner_id": seller and seller["partner_id"].id,
            "min_qty": seller and seller["min_qty"],
            "seller_uom_id": seller and seller["uom_id"].id,
            "seller_currency_id": seller and seller["currency_id"].id,
            "seller_price": seller and seller["price"],
            "discount": seller and seller["discount"],
            "state": state,
            "unit_cost": unit_cost,
            "cost": unit_cost * quantity,
            "share": need["kept"] / quantity if quantity else 1.0,
        }
