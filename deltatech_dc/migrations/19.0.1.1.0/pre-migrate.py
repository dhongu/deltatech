from odoo.tools import SQL


def migrate(cr, version):
    """`data_sheet` and `technical_specification` become text. Convert the columns in place,
    otherwise the ORM recreates them empty. 0 meant "not filled in"."""
    for column in ("data_sheet", "technical_specification"):
        cr.execute(
            SQL(
                "ALTER TABLE product_template ALTER COLUMN %(column)s TYPE varchar USING NULLIF(%(column)s, 0)::varchar",
                column=SQL.identifier(column),
            )
        )
