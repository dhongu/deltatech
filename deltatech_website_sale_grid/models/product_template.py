# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import itertools
import math

from odoo import fields, models

# every cell computes its own price and stock when the page is opened
GRID_COMBINATION_LIMIT = 300


class ProductTemplate(models.Model):
    _inherit = "product.template"

    website_order_grid = fields.Selection(
        [("grid", "Grid of variants"), ("selector", "Variant selector")],
        string="Order on Website",
        help="Grid of variants: the customer fills in a quantity for each variant and adds them to the cart at once.\n"
        "Empty: the setting of the website applies.\n"
        "The grid needs attributes that create the variants instantly.",
    )

    def _get_website_grid_lines(self):
        """Attribute lines the customer has to choose from; single values are the same for all the variants."""
        self.ensure_one()
        return self.valid_product_template_attribute_line_ids.filtered(
            lambda line: len(line.product_template_value_ids._only_active()) > 1
            or line.attribute_id.display_type == "multi"
            or line.product_template_value_ids._only_active().is_custom
        )

    def _is_website_grid_possible(self):
        self.ensure_one()
        lines = self._get_website_grid_lines()
        if not lines or self.type == "combo" or self.has_dynamic_attributes():
            return False
        values = lines.product_template_value_ids._only_active()
        if any(values.mapped("is_custom")) or any(
            attribute.create_variant != "always" or attribute.display_type == "multi"
            for attribute in lines.attribute_id
        ):
            return False
        combinations = math.prod(len(line.product_template_value_ids._only_active()) for line in lines)
        return combinations <= GRID_COMBINATION_LIMIT

    def _use_website_grid(self):
        self.ensure_one()
        website = self.env["website"].get_current_website()
        mode = self.website_order_grid or ("grid" if website.sale_order_grid else "selector")
        return mode == "grid" and self._is_website_grid_possible()

    def _get_website_grid_no_variant_values(self):
        """The single values that are not stored on the variant, written on the cart line as the shop does."""
        self.ensure_one()
        lines = self.valid_product_template_attribute_line_ids - self._get_website_grid_lines()
        return lines.product_template_value_ids._only_active().filtered(
            lambda value: value.attribute_id.create_variant == "no_variant"
        )

    def _get_website_grid_variants(self):
        """Variants the current visitor may add to the cart."""
        self.ensure_one()
        no_variant_values = self._get_website_grid_no_variant_values()
        return self.product_variant_ids.filtered(
            lambda variant: variant._is_add_to_cart_allowed()
            and self._is_combination_possible(variant.product_template_attribute_value_ids | no_variant_values)
        )

    def _get_website_grid(self):
        """Values of the grid on the product page, False when the page keeps the variant selector.

        The values of the first attribute are the columns, the combinations of the others are the rows, as in the
        grid of the sale order.
        """
        self.ensure_one()
        if not self._use_website_grid():
            return False
        lines = self._get_website_grid_lines()
        no_variant_values = self._get_website_grid_no_variant_values()
        website = self.env["website"].get_current_website()
        today = fields.Date.context_today(self)
        cells = {}
        for variant in self._get_website_grid_variants():
            product = variant.with_context(**variant._get_product_price_context(no_variant_values))
            info = self.with_context(website_sale_stock_get_quantity=True)._get_additionnal_combination_info(
                product, 1.0, product.uom_id, today, website
            )
            values = variant.product_template_attribute_value_ids.filtered(lambda v: v.attribute_line_id in lines)
            cells[frozenset(values.ids)] = {
                "product_id": variant.id,
                "price": info["price"],
                # keys of `website_sale_stock`, only for storable products
                "sold_out": bool(
                    info.get("is_storable") and not info.get("allow_out_of_stock_order") and info.get("free_qty", 1) < 1
                ),
            }
        if not cells:
            return False
        columns, *others = [line.product_template_value_ids._only_active() for line in lines]
        rows = [
            {
                "name": " • ".join(value.name for value in row),
                "cells": [cells.get(frozenset({column.id, *(value.id for value in row)})) for column in columns],
            }
            for row in itertools.product(*others)
        ]
        currency = website.currency_id
        prices = [cell["price"] for cell in cells.values()]
        return {
            "columns": columns,
            "rows": rows,
            "currency": currency,
            # the price of the page is enough when all the variants cost the same
            "show_prices": currency.compare_amounts(min(prices), max(prices)) != 0,
        }
