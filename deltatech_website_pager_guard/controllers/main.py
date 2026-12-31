# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from werkzeug.exceptions import NotFound

from odoo.exceptions import AccessError, UserError
from odoo.http import route
from odoo.models import Query

from odoo.addons.website_sale.controllers.main import WebsiteSale


class WebsiteSalePagerGuard(WebsiteSale):
    """Refuse shop listing pages that do not exist, or cannot be sorted.

    ``portal.controllers.portal.pager`` clamps an out-of-range page number to
    the last real page instead of refusing it, so ``/shop/page/999999`` answers
    200 with the content of the last page. Crawlers read that as "the page
    exists", follow the pattern upwards and never terminate: production logs
    showed 2.386 hits/day on a single ``/page/3467514`` URL, each paying for a
    full product search and QWeb render.
    """

    def _get_search_order(self, post):
        # Core pastes ``?order=`` verbatim into the ORDER BY and leaves it to
        # the ORM to reject, which it does with a ValueError - a 500 and a
        # traceback per hit. Crawlers send junk such as ``?order=1034054500``
        # (seen in production logs), so refuse it before any product search.
        order = post.get("order")
        if order and not self._is_valid_shop_order(order):
            raise NotFound()
        return super()._get_search_order(post)

    def _is_valid_shop_order(self, order):
        # Compile the clause with the ORM's own parser on a throwaway query:
        # it accepts exactly what the real search would, without touching
        # the database.
        template = self.env["product.template"]
        try:
            template._order_to_sql(Query(template).table, order)
        except (ValueError, UserError, AccessError):
            return False
        return True

    # Bare ``@route()``: ``_generate_routing_rules`` walks the MRO ancestors
    # first and ``update()``s each ``original_routing`` into the merged one, so
    # every key we omit is inherited from ``WebsiteSale.shop``. On 20.0 that
    # covers more than the shop URLs (including the nested
    # category routes added in 20.0) and ``auth``/``website``/``sitemap``: core
    # also declares ``list_as_website_content`` and
    # ``handle_params_access_error``, which a restated decorator would silently
    # drop. The decorator itself is still required: without it Odoo logs a
    # warning and applies ``route()`` on our behalf.
    @route()
    def shop(
        self,
        page=0,
        category=None,
        search="",
        min_price=0.0,
        max_price=0.0,
        tags="",
        on_sale=None,
        in_stock=None,
        **post,
    ):
        response = super().shop(
            page=page,
            category=category,
            search=search,
            min_price=min_price,
            max_price=max_price,
            tags=tags,
            on_sale=on_sale,
            in_stock=in_stock,
            **post,
        )

        # ``page`` is 0 on ``/shop`` itself, which always exists. Other modules
        # may answer with a template that has no pager (for instance a category
        # selection screen), hence the ``get``.
        #
        # No cheaper pre-search shortcut is possible here: the page count is
        # only known once the products are counted, and any hardcoded ceiling
        # would refuse real pages. A live catalogue was measured at 2.578 shop
        # pages, so even a generous-looking limit like 500 would have broken
        # four fifths of the listing. Refusing after ``super()`` still skips
        # the expensive part — ``request.render`` is lazy, so raising here
        # means the QWeb template is never rendered.
        pager = getattr(response, "qcontext", {}).get("pager")
        if page > 1 and pager and page > pager["page_count"]:
            raise NotFound()

        return response
