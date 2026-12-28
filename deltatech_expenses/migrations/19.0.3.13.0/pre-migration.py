# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tools import SQL


def migrate(cr, version):
    """The advance type of the existing deductions stays empty: with the column already there, it is not
    computed on update, so the old advances get no deadline and no wave of activities. The type can be
    chosen on the advances still open."""
    if not version:
        return
    cr.execute(SQL("ALTER TABLE deltatech_expenses_deduction ADD COLUMN IF NOT EXISTS advance_type varchar"))
