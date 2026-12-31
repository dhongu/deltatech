# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request

from odoo.addons.website.controllers.main import QueryURL
from odoo.addons.website_sale.const import SHOP_PATH


class WebsiteSaleCategory(http.Controller):
    # Query parameters carried into the links of a fetched branch. Mirrors what
    # ``WebsiteSale._shop_get_query_url_kwargs`` keeps, minus ``category``,
    # which the templates supply themselves. The attribute filters are no
    # longer a query parameter of their own in 20.0: core keeps them in the
    # session (``attribute_value_params``) and so does this endpoint.
    _KEPT_QUERY_PARAMS = (
        "search",
        "order",
        "min_price",
        "max_price",
        "tags",
        "on_sale",
        "in_stock",
    )

    @staticmethod
    def _is_accessible(categories):
        """Categories visible on the current website (20.0 dropped
        ``can_access_from_current_website``; core filters the same way)."""
        website = request.env.website
        return categories.filtered(lambda c: c.website_id.id in (False, website.id))

    @http.route(
        f"{SHOP_PATH}/category_children/<int:category_id>",
        type="http",
        auth="public",
        website=True,
        sitemap=False,
        readonly=True,
    )
    def shop_category_children(self, category_id, active_category=None, offcanvas=None, **kwargs):
        """Return the direct children of one collapsed sidebar branch.

        The listing page renders only the open branch (see
        ``lazy_collapse_categories_recursive``); the rest is fetched here when
        the visitor expands a node.

        ``active_category`` is the category the page itself is showing. It only
        drives the ``isOpen`` / underline state of the returned nodes, so an
        unknown or inaccessible id is simply ignored rather than refused.

        Any other query argument is the listing page's own filter state
        (``order``, ``min_price``, ``tags``, ...) and is fed back
        into ``QueryURL`` so the fetched links carry the same state as the ones
        rendered server-side.

        The response deliberately carries no ``qcontext``, so
        ``_register_website_track`` finds no template and skips visitor
        tracking — expanding a branch is navigation inside a page already
        counted, and the ``website_visitor`` upsert is a known contention point
        under crawler load.
        """
        Category = request.env["product.public.category"]

        parent = Category.browse(category_id).exists()
        if not parent or not self._is_accessible(parent):
            raise NotFound()

        children = self._is_accessible(parent.child_id)
        # Mirror the sidebar: portal users only ever see categories leading to a
        # published product, so a fetched branch must not reveal more than the
        # server-rendered one would.
        if not request.env.user._is_internal():
            children = children.filtered("has_published_products")
        if not children:
            return request.make_response("", headers=[("Content-Type", "text/html")])

        category = Category
        if active_category:
            try:
                candidate = Category.browse(int(active_category)).exists()
            except ValueError:
                candidate = Category
            if candidate and self._is_accessible(candidate):
                category = candidate

        # Rebuild the filter state from the raw args rather than from **kwargs:
        # a repeated parameter collapses to its last value in kwargs.
        #
        # Only the parameters core itself carries over are copied — see
        # ``WebsiteSale._shop_get_query_url_kwargs``. Anything else a visitor
        # appends to the URL is dropped instead of being woven into every link
        # on the page. ``category`` is absent on purpose: the templates pass
        # ``category=0`` to keep it out of these URLs.
        args = request.httprequest.args
        query = {}
        for key in self._KEPT_QUERY_PARAMS:
            values = args.getlist(key)
            if values:
                query[key] = values if len(values) > 1 else values[0]
        attribute_value_params = request.session.get("attribute_value_params", {})
        keep = QueryURL(SHOP_PATH, **query, **attribute_value_params)
        # Same reset as ``WebsiteSale._get_shop_filter_reset_params``: since 20.0
        # ``categorie_link`` builds its href with ``keep(..., **reset_filters)``.
        reset_filters = {
            **dict.fromkeys(attribute_value_params, 0),
            "tags": 0,
            "min_price": 0,
            "max_price": 0,
            "on_sale": 0,
            "in_stock": 0,
        }

        content = request.env["ir.ui.view"]._render_template(
            "deltatech_website_category.lazy_categories_children",
            {
                "children": children,
                "category": category,
                "search": "",
                "search_categories_ids": [],
                "keep": keep,
                "reset_filters": reset_filters,
                "shop_path": SHOP_PATH,
                "isOffcanvas": offcanvas == "1",
                "parentCategoryId": parent.id,
            },
        )
        return request.make_response(content, headers=[("Content-Type", "text/html")])
