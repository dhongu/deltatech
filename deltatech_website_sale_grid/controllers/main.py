# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from werkzeug.exceptions import NotFound

from odoo.http import request, route

from odoo.addons.website_sale.controllers.cart import Cart


class WebsiteSaleGrid(Cart):
    @route("/shop/cart/add_grid", type="http", auth="public", methods=["POST"], website=True, sitemap=False)
    def add_grid_to_cart(self, product_template_id, **post):
        """Add every filled in cell of the grid to the cart; the quantities are named `grid_qty_<product_id>`."""
        try:
            template = request.env["product.template"].browse(int(product_template_id)).exists()
        except ValueError:
            template = None
        if not template:
            raise NotFound()
        if not template._use_website_grid():
            return request.redirect(template.website_url)

        quantities, has_missing = self._get_grid_quantities(template, post)
        allowed = template._get_website_grid_variants()
        if not any(product in allowed for product in quantities):
            return request.redirect(f"{template.website_url}?grid_empty=1")

        order_sudo = request.cart or request.website._create_cart()
        cart = order_sudo.with_context(skip_cart_verification=True)
        no_variant_value_ids = template._get_website_grid_no_variant_values().ids
        warnings = []
        for product, quantity in quantities.items():
            if product not in allowed:
                warnings.append(request.env._("%(product)s is not available.", product=product.display_name))
                continue
            values = cart._cart_add(
                product_id=product.id, quantity=quantity, no_variant_attribute_value_ids=no_variant_value_ids
            )
            # the warning of an existing line is shown on the line
            if values.get("warning") and not values.get("line_id"):
                warnings.append(values["warning"])
        if has_missing:
            warnings.append(request.env._("Some variants are no longer available and were not added to your cart."))
        if warnings:
            order_sudo.shop_warning = "\n".join(dict.fromkeys(warnings))
        order_sudo._verify_cart_after_update()
        return request.redirect("/shop/cart")

    def _get_grid_quantities(self, template, post):
        """Positive quantities of the form, by variant, and whether some of them belong to no variant of the product.

        That is the case of the variants archived or deleted after the customer opened the page.
        """
        posted = {}
        for key, value in post.items():
            if not key.startswith("grid_qty_"):
                continue
            try:
                # whole quantities only, as everywhere in the shop
                product_id, quantity = int(key.removeprefix("grid_qty_")), int(value or 0)
            except ValueError:
                continue
            if quantity > 0:
                posted[product_id] = quantity
        quantities = {
            product: posted.pop(product.id) for product in template.product_variant_ids if product.id in posted
        }
        return quantities, bool(posted)
