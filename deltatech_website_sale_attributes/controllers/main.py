from odoo import fields, http

from odoo.addons.website_sale.controllers.main import WebsiteSale


class WebsiteSaleAttribute(WebsiteSale):
    @http.route()
    def shop(self, category=None, search="", **kwargs):
        # Only the two parameters this override actually reads are named; the
        # rest travels in ``kwargs`` untouched. The previous signature was
        # ``(page, category, search, ppg)`` and forwarded those positionally,
        # but core's fourth slot is ``min_price``, so ``ppg`` landed there: a
        # visitor passing ``?ppg=40`` got the catalogue silently filtered to
        # products over 40 while the page size stayed at its default. On 19.0
        # ``ppg`` is not even a core parameter any more, yet declaring it here
        # still captured it and pushed it into ``min_price``.
        #
        # Odoo always invokes endpoints as ``endpoint(**request.params)``
        # (``odoo/http.py``), so keyword forwarding is both correct and immune
        # to any further signature change.
        response = super().shop(category=category, search=search, **kwargs)
        # 20.0: a category given as a query parameter (or without its parents in the path) is
        # redirected to its nested URL; the redirect has no qcontext to complete.
        if not hasattr(response, "qcontext"):
            return response

        if category and search:
            # Folosim domeniul construit de WebsiteSale pentru product.template
            website = self.env.website
            website_domain = website.website_domain()

            # Traducem domeniul pentru modelul product.template.attribute.value
            def _to_ptav(dom):
                res = []
                for term in dom:
                    if isinstance(term, list | tuple):
                        if len(term) == 3:
                            field, op, val = term
                            # Dacă e deja pe o cale, doar prefixăm cu product_tmpl_id.
                            if field.startswith("product_tmpl_id."):
                                res.append((field, op, val))
                            elif field == "id":
                                # Filtru direct pe ID-ul template-ului
                                res.append(("product_tmpl_id", op, val))
                            else:
                                res.append((f"product_tmpl_id.{field}", op, val))
                        else:
                            # termeni necanonici, lăsăm neschimbați
                            res.append(term)
                    else:
                        # operatori logici | & !
                        res.append(term)
                return res

            ptav_domain = fields.Domain.AND(
                [
                    _to_ptav(website_domain),
                    [("website_visible", "=", True)],
                ]
            )

            # Obținem valorile distincte prin _read_group (evită materializarea tuturor produselor)
            groups = self.env["product.template.attribute.value"]._read_group(
                domain=ptav_domain,
                groupby=["product_attribute_value_id"],
                aggregates=[],
            )
            value_ids = self.env["product.attribute.value"].browse([g[0].id for g in groups if g[0]])

            if category:
                # se ascund restul de categorii (păstrăm logica existentă)
                categories = response.qcontext.get("category")
                response.qcontext.update(categories=categories)
        else:
            domain = [("visibility", "=", "visible")]
            value_ids = self.env["product.attribute.value"].search(domain)

        response.qcontext.update(value_ids=value_ids)
        return response
