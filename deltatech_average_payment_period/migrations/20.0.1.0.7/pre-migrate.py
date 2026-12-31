# Copyright (c) 2026-now Terrabit Solutions All Rights Reserved
# See README.rst file on addons root folder for license details

from odoo.tools import SQL
from odoo.tools.sql import column_exists, rename_column


def migrate(cr, version):
    """payment_date -> full_payment_date on account.move.line.

    Since Odoo 19, account defines its own account.move.line.payment_date ("Next Payment Date", not
    stored). Keep the stored payment dates under the new name and drop this module's claim on the
    standard field, so that the end of the upgrade does not remove the field of account.
    Idempotent: a database upgraded from 19.0 (>= 19.0.1.0.7) already has full_payment_date.
    """
    if not version:
        return
    if column_exists(cr, "account_move_line", "payment_date") and not column_exists(
        cr, "account_move_line", "full_payment_date"
    ):
        rename_column(cr, "account_move_line", "payment_date", "full_payment_date")
    cr.execute(
        SQL(
            "DELETE FROM ir_model_data WHERE module = %s AND name = %s",
            "deltatech_average_payment_period",
            "field_account_move_line__payment_date",
        )
    )
