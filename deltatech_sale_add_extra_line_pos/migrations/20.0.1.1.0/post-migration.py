# ©  2026 Deltatech
# See README.rst file on addons root folder for license details


def migrate(cr, version):
    """Flag the extra lines of the existing receipts, so that they are returned with their products.

    Before this version nothing told the generated line apart. It is taken from the current
    configuration of the products: a sold line of the extra product of another line of the receipt.
    """
    cr.execute(
        """
        UPDATE pos_order_line AS extra
           SET is_extra_line = TRUE
         WHERE extra.qty > 0
           AND extra.refunded_orderline_id IS NULL
           AND extra.is_extra_line IS NOT TRUE
           AND extra.product_id IN (
                   SELECT extra_product_id FROM product_template WHERE extra_product_id IS NOT NULL
               )
           AND EXISTS (
                   SELECT 1
                     FROM pos_order_line AS main
                     JOIN product_product AS product ON product.id = main.product_id
                     JOIN product_template AS template ON template.id = product.product_tmpl_id
                    WHERE main.order_id = extra.order_id
                      AND main.id != extra.id
                      AND main.qty > 0
                      AND template.extra_product_id = extra.product_id
               )
        """
    )
