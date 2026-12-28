from odoo.tools import SQL


def migrate(cr, version):
    """`data_sheet` and `technical_specification` become text. Convert the columns in place,
    otherwise the ORM recreates them empty. 0 meant "not filled in".

    Databases upgraded from 19.0.1.1.0 already have text columns: leave them as they are."""
    cr.execute(
        """
        SELECT column_name
          FROM information_schema.columns
         WHERE table_schema = current_schema
           AND table_name = 'product_template'
           AND column_name IN ('data_sheet', 'technical_specification')
           AND data_type = 'integer'
        """
    )
    for (column,) in cr.fetchall():
        cr.execute(
            SQL(
                "ALTER TABLE product_template ALTER COLUMN %(column)s TYPE varchar USING NULLIF(%(column)s, 0)::varchar",
                column=SQL.identifier(column),
            )
        )
