from odoo.addons.website_sale.controllers.main import WebsiteSale


class WebsiteSaleAttributeFilter(WebsiteSale):
    """Narrow the attribute filter values to the products actually found.

    Since 20.0 core already lists, per attribute, only the values used by the
    products matching the search and the category (``pavs_per_attribute``),
    ignoring every other filter. This module narrows them further, facet style:

    * an attribute without a selection shows only the values used by the
      products found with all the filters applied (other attributes, tags,
      price, on sale / in stock);
    * an attribute with a selection shows the values available when only its
      own selection is ignored, so several values of the same attribute can be
      combined; the selected values always stay visible so they can be cleared.

    The hook is ``_get_additional_shop_values``, so ``shop`` (and its nested
    category routes) is left untouched.
    """

    def _get_additional_shop_values(self, values, **kwargs):
        res = super()._get_additional_shop_values(values, **kwargs)
        pavs_per_attribute = values.get("pavs_per_attribute")
        search_product = values.get("search_product")
        if pavs_per_attribute is None or search_product is None:
            return res

        attrib_values = values.get("attrib_values") or {}
        Line = self.env["product.template.attribute.line"].sudo()

        def used_values(templates_domain_or_ids, attribute):
            lines = Line.search(
                [
                    ("product_tmpl_id", "in", templates_domain_or_ids),
                    ("attribute_id", "=", attribute.id),
                ]
            )
            return set(lines.value_ids.ids)

        # Values used by the products found with every filter applied.
        found_lines = Line.search([("product_tmpl_id", "in", search_product.ids)])
        found_value_ids = set(found_lines.value_ids.ids)

        active_value_ids = set()
        for attribute in list(pavs_per_attribute):
            selected_ids = set(attrib_values.get(attribute.id) or [])
            if selected_ids:
                other_selection = {k: v for k, v in attrib_values.items() if k != attribute.id}
                domain = self._get_shop_domain(
                    values.get("search"),
                    values.get("category"),
                    other_selection,
                    tags=values.get("tags") or None,
                )
                templates = self.env["product.template"]._search(domain)
                allowed_ids = used_values(templates, attribute) | selected_ids
            else:
                allowed_ids = found_value_ids
            pavs = pavs_per_attribute[attribute].filtered(lambda v, ids=allowed_ids: v.id in ids)
            pavs_per_attribute[attribute] = pavs
            active_value_ids.update(pavs.ids)

        attributes = values.get("attributes")
        if attributes is not None:
            res["attributes"] = attributes.filtered(lambda a: pavs_per_attribute[a])
        # Kept for templates of other modules that relied on it in 19.0.
        res["active_attribute_value_ids"] = active_value_ids
        return res
