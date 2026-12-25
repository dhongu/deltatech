from odoo.tools import SQL


def migrate(cr, version):
    """Record on the existing extra lines the main product and the multiplier they were made with.

    The multiplier is the one set on the product when it explains the quantity of the extra
    line. Otherwise (the setting changed since then, or the quantity was corrected by hand) it
    is the ratio of the two quantities, so that the quantities of the existing orders do not
    change. It stays empty when it cannot be known (only one of the quantities is 0).
    """
    if not version:
        return
    cr.execute(
        SQL(
            """
            WITH pair AS (
                SELECT extra.id,
                       main.product_id,
                       extra.product_uom_qty::numeric AS extra_qty,
                       -- as `uom.uom._compute_quantity`: a box of 12 has the factor 12
                       main.product_uom_qty::numeric
                           * COALESCE(line_uom.factor / NULLIF(product_uom.factor, 0), 1)::numeric AS main_qty,
                       COALESCE(NULLIF(template.extra_qty, 0), 1)::numeric AS multiplier,
                       COALESCE(
                           (SELECT digits FROM decimal_precision WHERE name = 'Product Unit'), 2
                       ) AS digits
                  FROM sale_order_line extra
                  JOIN sale_order_line main
                    ON main.order_id = extra.order_id
                   AND main.line_uuid = extra.line_uuid
                   AND main.is_extra_line IS NOT TRUE
                  JOIN product_product product ON product.id = main.product_id
                  JOIN product_template template ON template.id = product.product_tmpl_id
             LEFT JOIN uom_uom line_uom ON line_uom.id = main.product_uom_id
             LEFT JOIN uom_uom product_uom ON product_uom.id = template.uom_id
                 WHERE extra.is_extra_line
                   AND extra.extra_source_product_id IS NULL
            )
            UPDATE sale_order_line line
               SET extra_source_product_id = pair.product_id,
                   extra_qty_multiplier = CASE
                       WHEN ROUND(pair.main_qty * pair.multiplier, pair.digits) = ROUND(pair.extra_qty, pair.digits)
                       THEN pair.multiplier
                       WHEN pair.main_qty = 0 OR pair.extra_qty = 0 THEN NULL
                       ELSE pair.extra_qty / pair.main_qty
                   END
              FROM pair
             WHERE line.id = pair.id
            """
        )
    )
