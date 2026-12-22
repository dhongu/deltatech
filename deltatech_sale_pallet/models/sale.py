# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

import math

from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # Nume propriu (nu `onchange_order_line`): alte module (ex.
    # deltatech_sale_add_extra_line) definesc `onchange_order_line` fără super(),
    # iar Odoo înregistrează un singur onchange per nume de metodă.
    @api.onchange("order_line")
    def _onchange_order_line_pallet(self):
        pallets = self.recompute_pallet_lines(delete_if_under=True)
        for line in self.order_line:
            pallet = pallets.pop(line.product_id.id, False)
            if pallet:
                # line.product_uom_qty = max(pallet["product_uom_qty"], line.product_uom_qty)
                line.product_uom_qty = pallet["product_uom_qty"]
            elif line.is_pallet_line and line.product_id.id not in pallets:
                # linie de palet generată, al cărei produs principal nu mai e pe comandă
                self._drop_obsolete_pallet_line(line)

        for product_id in pallets:
            if pallets and pallets[product_id]["product_uom_qty"]:
                order_line = self.order_line.new(dict(pallets[product_id], is_pallet_line=True))
                # `_onchange_product_id_warning` nu există în O19 nativ; e adus
                # doar de deltatech_sale_margin. Apelăm doar dacă e disponibil.
                if hasattr(order_line, "_onchange_product_id_warning"):
                    order_line._onchange_product_id_warning()
                # order_line.product_uom_change()

    def _drop_obsolete_pallet_line(self, line):
        """Elimină o linie de palet generată care nu mai are produs principal.

        Liniile salvate ale unei comenzi confirmate nu pot fi șterse: li se pune
        cantitatea 0. Liniile de palet adăugate manual (fără `is_pallet_line`) nu
        sunt atinse.
        """
        if self.state == "sale" and line._origin.id:
            line.product_uom_qty = 0.0
        else:
            self.order_line -= line

    def recompute_pallet_lines(self, delete_if_under=False):
        """Numărul de paleți necesar, pe fiecare produs palet.

        Paleții se calculează pe cantitatea însumată a tuturor liniilor care
        folosesc același palet (#4523): 60 + 60 de bucăți la 100 pe palet dau
        1 palet. Fiecare linie contribuie cu fracțiunea ei de palet
        (cantitate / cantitate minimă), ca produsele cu cantități minime
        diferite să poată împărți același palet.
        """
        pallets = {}
        lines = self.order_line.filtered(lambda sol: sol.product_id.pallet_product_id and sol.product_id.pallet_qty_min)
        for pallet_product in lines.product_id.pallet_product_id:
            pallet_lines = lines.filtered(lambda sol, pallet=pallet_product: sol.product_id.pallet_product_id == pallet)
            pallets[pallet_product.id] = {
                "product_uom_qty": pallet_lines._compute_pallet_number_total(delete_if_under),
                "product_id": pallet_product.id,
                "state": "draft",
                "order_id": self.id,
            }
        return pallets


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    is_pallet_line = fields.Boolean(
        string="Generated Pallet Line",
        copy=True,
        help="Line added automatically for the pallets required by the other lines.",
    )

    def compute_pallet_number(self, delete_if_under=False):
        self.ensure_one()
        res = 0
        if self.product_id.pallet_product_id and self.product_id.pallet_qty_min:
            if self.product_id.pallet_qty_min > self.product_uom_qty:
                if delete_if_under:
                    res = 0
                else:
                    res = 1
            else:
                pallets = self.product_uom_qty / self.product_id.pallet_qty_min
                # toleranța = jumătate din precizia cantității, raportată la un palet,
                # ca erorile de virgulă mobilă să nu schimbe numărul de paleți
                digits = self.env["decimal.precision"].precision_get("Product Unit")
                epsilon = 0.5 * 10**-digits / self.product_id.pallet_qty_min
                if delete_if_under:
                    res = math.floor(pallets + epsilon)  # round down
                else:
                    res = math.ceil(pallets - epsilon)  # round up
        return res

    def _compute_pallet_number_total(self, delete_if_under=False):
        """Numărul de paleți pentru cantitatea însumată a liniilor din `self`.

        Toate liniile trebuie să folosească același palet. Rotunjirea e aceeași
        ca în `compute_pallet_number`: în jos (doar paleți plini) cu
        `delete_if_under`, altfel în sus.
        """
        digits = self.env["decimal.precision"].precision_get("Product Unit")
        pallets = 0.0
        epsilon = 0.0
        for line in self:
            qty_min = line.product_id.pallet_qty_min
            if not (line.product_id.pallet_product_id and qty_min):
                continue
            pallets += line.product_uom_qty / qty_min
            # toleranța = jumătate din precizia cantității, raportată la un palet,
            # ca erorile de virgulă mobilă să nu schimbe numărul de paleți
            epsilon += 0.5 * 10**-digits / qty_min
        if delete_if_under:
            return max(math.floor(pallets + epsilon), 0)  # round down
        return max(math.ceil(pallets - epsilon), 0)  # round up
