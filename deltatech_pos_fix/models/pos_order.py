from odoo import models


class PosOrderLine(models.Model):
    _inherit = "pos.order.line"

    def _prepare_base_lines_for_taxes_computation(self):
        base_lines = super()._prepare_base_lines_for_taxes_computation()

        for base_line in base_lines:
            line = base_line["record"]
            if not line.order_id.fiscal_position_id:
                continue
            # În JS este: const original_taxes = this.tax_ids || product.taxes_id;
            # Aici line.tax_ids sunt taxele de pe linie (originale din POS înainte de mapare)
            original_taxes = line.tax_ids
            new_taxes = base_line["tax_ids"]

            # Dacă taxele s-au schimbat prin poziția fiscală, trebuie să adaptăm prețul unitar
            # Odoo core folosește prețul unitar direct, ceea ce e greșit dacă taxele incluse s-au schimbat
            if set(original_taxes.ids) != set(new_taxes.ids):
                base_line["price_unit"] = self.env["account.tax"]._adapt_price_unit_to_another_taxes(
                    line.price_unit,
                    line.product_id,
                    original_taxes,
                    new_taxes,
                    product_uom=line.product_uom_id,
                )

        return base_lines
