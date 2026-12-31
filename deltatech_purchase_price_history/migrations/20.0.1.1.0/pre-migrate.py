# ©  2024-now Deltatech
# See README.rst file on addons root folder for license details


def migrate(cr, version):
    # The fields become company dependent (jsonb). A float column cannot be cast to jsonb, so the old
    # columns are dropped; the ORM creates them again and post-migrate computes the values.
    cr.execute(
        """
        ALTER TABLE product_template
            DROP COLUMN IF EXISTS min_purchase_price,
            DROP COLUMN IF EXISTS max_purchase_price,
            DROP COLUMN IF EXISTS avg_purchase_price
        """
    )
