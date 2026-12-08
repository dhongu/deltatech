# ©  2024-now Deltatech
#              Dan Stoica <danila(@)terrabit(.)ro
# See README.rst file on addons root folder for license details


from odoo import fields, models
from odoo.tools import SQL


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # company dependent: the values are stored per company, in the company currency (jsonb {company_id: value})
    min_purchase_price = fields.Float(
        string="Minimum purchase price", digits="Product Price", company_dependent=True, readonly=True
    )
    max_purchase_price = fields.Float(
        string="Maximum purchase price", digits="Product Price", company_dependent=True, readonly=True
    )
    avg_purchase_price = fields.Float(
        string="Average purchase price", digits="Product Price", company_dependent=True, readonly=True
    )

    def compute_purchase_history(self):
        """Compute the minimum, maximum and average purchase price of the last 12 months, per company.

        The unit price of a vendor bill line is its balance (company currency, without taxes, after discount)
        divided by its quantity converted to the unit of measure of the product. Only the product lines with
        a positive quantity and amount are taken into account. The products without bills in the last
        12 months are reset.
        """
        self.env.flush_all()
        query = SQL(
            """
        WITH bill_lines AS (
            SELECT
                pp.product_tmpl_id,
                aml.company_id,
                aml.balance / (aml.quantity * COALESCE(line_uom.factor, tmpl_uom.factor) / tmpl_uom.factor)
                    AS price_unit
            FROM account_move_line aml
            JOIN account_move am ON am.id = aml.move_id
            JOIN product_product pp ON pp.id = aml.product_id
            JOIN product_template tmpl ON tmpl.id = pp.product_tmpl_id
            JOIN uom_uom tmpl_uom ON tmpl_uom.id = tmpl.uom_id
            LEFT JOIN uom_uom line_uom ON line_uom.id = aml.product_uom_id
            WHERE
                aml.display_type = 'product'
                AND aml.quantity > 0
                AND aml.balance > 0
                AND am.move_type = 'in_invoice'
                AND am.state = 'posted'
                AND am.date >= (CURRENT_DATE - INTERVAL '12 months')
        ),
        company_stats AS (
            SELECT
                product_tmpl_id,
                company_id,
                MIN(price_unit) AS min_price,
                MAX(price_unit) AS max_price,
                AVG(price_unit) AS avg_price
            FROM bill_lines
            GROUP BY product_tmpl_id, company_id
        ),
        price_stats AS (
            SELECT
                product_tmpl_id,
                jsonb_object_agg(company_id::text, min_price) AS min_price,
                jsonb_object_agg(company_id::text, max_price) AS max_price,
                jsonb_object_agg(company_id::text, avg_price) AS avg_price
            FROM company_stats
            GROUP BY product_tmpl_id
        )
        UPDATE product_template pt
        SET
            min_purchase_price = ps.min_price,
            max_purchase_price = ps.max_price,
            avg_purchase_price = ps.avg_price
        FROM product_template tmpl
        LEFT JOIN price_stats ps ON ps.product_tmpl_id = tmpl.id
        WHERE
            pt.id = tmpl.id
            AND (
                pt.min_purchase_price IS DISTINCT FROM ps.min_price
                OR pt.max_purchase_price IS DISTINCT FROM ps.max_price
                OR pt.avg_purchase_price IS DISTINCT FROM ps.avg_price
            );
            """
        )
        self.env.cr.execute(query)
        self.invalidate_model(["min_purchase_price", "max_purchase_price", "avg_purchase_price"])
