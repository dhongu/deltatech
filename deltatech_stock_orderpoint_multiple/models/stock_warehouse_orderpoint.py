# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.tools import float_compare, float_is_zero


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    qty_multiple = fields.Float(
        string="Multiple Quantity",
        digits="Product Unit",
        default=0,
        help="The procurement quantity will be rounded to a multiple of this field "
        "quantity: down when a maximum quantity is set (so the order stays within "
        "it), up otherwise. It is never rounded down to zero - a rule that needs "
        "less than one multiple orders one full multiple instead of nothing. If it "
        "is 0, the native 'Replenishment UoM' mechanism applies instead (if set), "
        "or no rounding is applied.",
    )

    _qty_multiple_non_negative = models.Constraint(
        "CHECK(qty_multiple >= 0)",
        "Multiple Quantity must be greater than or equal to zero.",
    )

    @api.depends("qty_multiple")
    def _compute_qty_to_order_computed(self):
        # the stored "To Order" follows the multiple too, not only min/max/product
        return super()._compute_qty_to_order_computed()

    def _get_multiple_rounded_qty(self, qty_to_order):
        """EXTENDS 'stock' - restaura rotunjirea prin `qty_multiple`.

        Odoo a eliminat acest camp in 19.0, inlocuindu-l cu `replenishment_uom_id`
        (o unitate de masura ce trebuie legata explicit de produs/furnizor). Daca
        `qty_multiple` e setat pe orderpoint, aplicam rotunjirea directa - ca in
        Odoo <= 18.0 - fara sa fie nevoie de nicio unitate de masura suplimentara.
        Altfel, se pastreaza mecanismul nativ (`super()`).

        Fata de Odoo 18.0 exista o singura abatere, deliberata: cand exista un
        plafon (`product_max_qty`), rotunjirea se face in jos ca sa nu-l depaseasca,
        dar nu pana la 0. Daca necesarul e mai mic decat multiplul, rotunjirea nativa
        il duce la zero si regula nu mai comanda *niciodata* - un plafon sub multiplu
        dezactiveaza regula in tacere. In cazul asta comandam un multiplu intreg;
        depasirea plafonului e preferabila unei reguli moarte.
        """
        self.ensure_one()
        # 20.0: uom.uom.rounding a disparut - precizia e cea globala "Product Unit"
        # (aceeasi folosita de uom.uom.compare()/is_zero()); fara singleton pe uom_id,
        # care poate fi gol pe o linie noua din lista editabila.
        digits = self.env["decimal.precision"].precision_get("Product Unit")
        if float_compare(self.qty_multiple, 0.0, precision_digits=digits) <= 0:
            return super()._get_multiple_rounded_qty(qty_to_order)

        remainder = qty_to_order % self.qty_multiple
        if (
            float_compare(remainder, 0.0, precision_digits=digits) > 0
            and float_compare(self.qty_multiple - remainder, 0.0, precision_digits=digits) > 0
        ):
            capped = not float_is_zero(self.product_max_qty, precision_digits=digits)
            if capped and float_compare(qty_to_order - remainder, 0.0, precision_digits=digits) > 0:
                qty_to_order -= remainder
            else:
                qty_to_order += self.qty_multiple - remainder
        return qty_to_order
