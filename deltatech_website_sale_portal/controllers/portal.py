# ©  2008-2023 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from urllib.parse import urlencode

from odoo import http
from odoo.fields import Domain
from odoo.http import request

from odoo.addons.sale.controllers import portal


class CustomerPortal(portal.CustomerPortal):
    def _get_sale_searchbar_sortings(self):
        sortings = super()._get_sale_searchbar_sortings()
        sortings.update(
            {
                "name": {"label": self.env._("Order Name"), "order": "name"},
                "client_order_ref": {"label": self.env._("Client Reference"), "order": "client_order_ref"},
            }
        )
        return sortings

    def _prepare_quotations_domain(self, partner):
        domain = super()._prepare_quotations_domain(partner)
        domain = self._prepare_domain_search(domain)
        return domain

    def _prepare_orders_domain(self, partner):
        domain = super()._prepare_orders_domain(partner)
        domain = self._prepare_domain_search(domain)
        return domain

    def _prepare_domain_search(self, domain):
        if "search" in request.params and request.params["search"]:
            search = request.params["search"]
            if search:
                search_in = request.params.get("search_in", "all")

                if search_in == "name":
                    domain = Domain.AND([domain, [("name", "ilike", search)]])
                if search_in == "client_order_ref":
                    domain = Domain.AND([domain, [("client_order_ref", "ilike", search)]])
                if search_in == "all":
                    domain = Domain.AND(
                        [domain, ["|", ("name", "ilike", search), ("client_order_ref", "ilike", search)]]
                    )
        return domain

    def _prepare_sale_portal_rendering_values(self, *args, **kwargs):
        values = super()._prepare_sale_portal_rendering_values(*args, **kwargs)
        search = request.params.get("search")
        if search:
            values["search"] = search
            # the native pager only carries date and sort arguments: keep the search on the other pages
            query = urlencode({"search": search, "search_in": request.params.get("search_in", "all")})
            pager = values.get("pager") or {}
            links = [pager.get(key) for key in ("page", "page_first", "page_previous", "page_next", "page_last")]
            links += pager.get("pages", [])
            for link in links:
                if link and link.get("url"):
                    link["url"] = "{}{}{}".format(link["url"], "&" if "?" in link["url"] else "?", query)
        return values

    def _get_sale_searchbar_inputs(self):
        return {
            "client_order_ref": {"label": self.env._("Search in Client Reference"), "input": "client_order_ref"},
            "name": {"label": self.env._("Search in Name"), "input": "name"},
            "all": {"label": self.env._("Search in All"), "input": "all"},
        }

    @http.route()
    def portal_my_quotes(self, **kwargs):
        result = super().portal_my_quotes(**kwargs)
        result.qcontext["searchbar_inputs"] = self._get_sale_searchbar_inputs()
        result.qcontext["search_in"] = request.params.get("search_in", "all")
        return result

    @http.route()
    def portal_my_orders(self, **kwargs):
        result = super().portal_my_orders(**kwargs)
        result.qcontext["searchbar_inputs"] = self._get_sale_searchbar_inputs()
        result.qcontext["search_in"] = request.params.get("search_in", "all")
        return result
