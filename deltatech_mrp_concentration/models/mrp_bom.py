# ©  2024 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models


def convert_concentration_qty(qty, from_uom, to_uom):
    """Convert ``qty`` from the finished product UoM to the UoM of a component line.

    Incompatible UoM categories cannot be converted, the quantity is kept as is.
    """
    if not from_uom or not to_uom:
        return qty
    return from_uom._compute_quantity(qty, to_uom, round=False, raise_if_failure=False)


class MrpBom(models.Model):
    _inherit = "mrp.bom"

    concentration = fields.Float(string="Concentration", help="Concentration of the final product")
    concentration_primary = fields.Float(string="Concentration Primary", help="Concentration of the main ingredient")

    @api.onchange("concentration_primary", "concentration", "product_qty")
    def _onchange_concentration_primary(self):
        if not self.concentration_primary:
            return
        primary_bom_line = self.bom_line_ids.filtered(lambda x: x.ingredient_type == "primary")
        if primary_bom_line:
            # cantitatea de baza * concentatia produsului finit / concentratia ingredientului principal
            # (in UoM-ul produsului finit, apoi convertita in UoM-ul fiecarei linii)
            fp_uom = self.product_uom_id
            primary_qty = self.product_qty * self.concentration / self.concentration_primary
            primary_bom_line.product_qty = convert_concentration_qty(
                primary_qty, fp_uom, primary_bom_line.product_uom_id
            )

            # dilution adds the secondary ingredient, concentration produces a by-product:
            # the group not used by the current ratio is set to zero
            diff = self.product_qty - primary_qty
            secondary_bom_line = self.bom_line_ids.filtered(lambda x: x.ingredient_type == "secondary")
            for line in secondary_bom_line:
                line.product_qty = convert_concentration_qty(max(diff, 0.0), fp_uom, line.product_uom_id)
            for byproduct in self.byproduct_ids:
                byproduct.product_qty = convert_concentration_qty(max(-diff, 0.0), fp_uom, byproduct.product_uom_id)


class MrpBomLine(models.Model):
    _inherit = "mrp.bom.line"

    ingredient_type = fields.Selection(
        [("primary", "Primary"), ("secondary", "Secondary"), ("normal", "Normal")],
        string="Ingredient Type",
        default="normal",
    )
