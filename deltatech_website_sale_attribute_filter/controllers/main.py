from odoo.http import request

from odoo.addons.website_sale.controllers.main import WebsiteSale


class WebsiteSaleAttributeFilter(WebsiteSale):
    def _shop_lookup_products(self, options, post, search, website):
        # Păstrăm parametrii căutării pe request (nu pe self: instanța controllerului e partajată
        # între cereri), ca shop() să poată repeta căutarea fără selecția unui atribut.
        request.deltatech_attribute_filter_lookup = (dict(options), dict(post), search, website)
        return super()._shop_lookup_products(options, post, search, website)

    def shop(self, page=0, category=None, search="", min_price=0.0, max_price=0.0, tags="", **post):
        response = super().shop(
            page=page, category=category, search=search, min_price=min_price, max_price=max_price, tags=tags, **post
        )
        if not hasattr(response, "qcontext") or not response.qcontext:
            return response

        # Initialize to avoid errors in templates if not set
        response.qcontext.setdefault("active_attribute_value_ids", set())

        search_product = response.qcontext.get("search_product")
        attrib_values = response.qcontext.get("attrib_values") or {}
        # Și pe rezultat gol, dacă sunt filtre bifate: altfel atributele bifate (singurele pe care
        # core le mai afișează) ar arăta toate valorile, nu doar pe cele relevante.
        if search_product or attrib_values:
            active_value_ids = self._get_active_attribute_value_ids(search_product) if search_product else set()
            if attrib_values:
                active_value_ids = self._get_faceted_attribute_value_ids(active_value_ids, attrib_values)
            response.qcontext.update(active_attribute_value_ids=active_value_ids)

        return response

    def _get_active_attribute_value_ids(self, products, attribute=None):
        """Valorile de atribute folosite de produsele date, opțional doar ale unui atribut."""
        domain = [("product_tmpl_id", "in", products.ids)]
        if attribute:
            domain.append(("attribute_id", "=", attribute))
        ptals = request.env["product.template.attribute.line"].sudo().search(domain)
        return set(ptals.value_ids.ids)

    def _get_faceted_attribute_value_ids(self, active_value_ids, attrib_values):
        """Căutare fațetată: valorile unui atribut filtrat se iau din rezultatul calculat fără
        selecția acelui atribut (dar cu toate celelalte filtre), ca valorile lui să poată fi
        combinate (Odoo le leagă cu SAU). Atributele nefiltrate rămân pe rezultatul curent."""
        lookup = getattr(request, "deltatech_attribute_filter_lookup", None)
        if not lookup:
            return active_value_ids
        options, post, search, website = lookup
        values = request.env["product.attribute.value"].sudo().browse(active_value_ids)
        result = set(values.filtered(lambda v: v.attribute_id.id not in attrib_values).ids)
        for attribute_id in attrib_values:
            others = {k: v for k, v in attrib_values.items() if k != attribute_id}
            facet_options = dict(options, attribute_value_dict=others)
            products = super()._shop_lookup_products(facet_options, dict(post), search, website)[2]
            result |= self._get_active_attribute_value_ids(products, attribute_id)
            # Valorile bifate rămân mereu în filtru, ca să poată fi debifate, chiar dacă selecția
            # altui atribut exclude toate produsele lor.
            result |= set(attrib_values[attribute_id])
        return result
