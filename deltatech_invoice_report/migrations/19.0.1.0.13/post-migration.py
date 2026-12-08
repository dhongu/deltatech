# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Drop the ``last_sale_date`` column of ``product.template``.

The field was declared but never written nor shown in a view; it was removed
from the model in 19.0.1.0.13 (INVOICEHISTORY-002). The module upgrade drops
the field metadata, but not the database column.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute("ALTER TABLE product_template DROP COLUMN IF EXISTS last_sale_date")
