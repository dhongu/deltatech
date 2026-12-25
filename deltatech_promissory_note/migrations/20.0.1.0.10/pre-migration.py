# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo.tools import SQL
from odoo.tools.sql import column_exists, create_column

TABLE = "promissory_note"


def migrate(cr, version):
    """Fill the new company of the existing notes, before the multi-company rule applies.

    The company comes from the linked invoice, else from the company whose partner is the
    beneficiary (customer note) or the issuer (vendor note). The other notes get the first
    company. A company already set (19.0.1.0.11) is kept.
    """
    if not column_exists(cr, TABLE, "company_id"):
        create_column(cr, TABLE, "company_id", "int4")
    cr.execute(
        SQL(
            """
            UPDATE promissory_note note
               SET company_id = move.company_id
              FROM account_move move
             WHERE move.id = note.invoice_id
               AND note.company_id IS NULL
            """
        )
    )
    cr.execute(
        SQL(
            """
            UPDATE promissory_note note
               SET company_id = company.id
              FROM (SELECT partner_id, MIN(id) AS id FROM res_company GROUP BY partner_id) company
             WHERE company.partner_id = CASE WHEN note.type = 'vendor' THEN note.issuer_id ELSE note.beneficiary_id END
               AND note.company_id IS NULL
            """
        )
    )
    cr.execute(
        SQL("UPDATE promissory_note SET company_id = (SELECT MIN(id) FROM res_company) WHERE company_id IS NULL")
    )
