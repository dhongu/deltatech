# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _get_website_pallet_price(self, combination_info):
        """Prețul pe palet afișat în magazin, pe aceeași bază ca prețul unitar
        de pe pagina produsului: lista de prețuri și poziția fiscală ale
        site-ului, afișarea cu sau fără taxe, moneda site-ului.

        `pallet_price` din backend rămâne prețul de vânzare brut; aici se
        folosește `_get_combination_info`, ca în rest al paginii (#4524).

        :param dict combination_info: rezultatul `_get_combination_info` al
            produsului afișat (variabila `combination_info` din pagina produsului)
        :return: prețul pentru `pallet_qty_min` unități plus prețul unui palet
        :rtype: float
        """
        self.ensure_one()
        qty = self.pallet_qty_min
        if not qty:
            return 0.0
        # cantitatea paletului, ca să se aplice și regulile pe cantitate ale listei
        info = self._get_combination_info(
            combination=combination_info.get("combination"),
            product_id=combination_info.get("product_id") or False,
            add_qty=qty,
        )
        price = info["price"] * qty
        # paletul nu este de regulă publicat în magazin, iar vizitatorul nu îl
        # poate citi; sudo() păstrează utilizatorul curent, deci lista de prețuri,
        # poziția fiscală și partenerul folosite la taxe rămân ale vizitatorului
        pallet = self.sudo().pallet_product_id
        if pallet:
            pallet_info = pallet.product_tmpl_id._get_combination_info(product_id=pallet.id)
            price += pallet_info["price"]
        return price
