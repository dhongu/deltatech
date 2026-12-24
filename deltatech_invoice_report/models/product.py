# ©  2015-2019 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.tools import SQL


class ProductInvoiceHistory(models.TransientModel):
    _name = "product.invoice.history"
    _description = "product.invoice.history"
    _order = "year desc"

    template_id = fields.Many2one("product.template")
    year = fields.Char(string="Year")
    qty_in = fields.Float(string="Qty In", digits="Product Unit of Measure")
    qty_out = fields.Float(string="Qty Out", digits="Product Unit of Measure")


class ProductTemplate(models.Model):
    _inherit = "product.template"

    invoice_history = fields.One2many("product.invoice.history", "template_id")
    last_invoice_history_computed = fields.Datetime(string="Last Computed Invoice History", readonly=True)

    def refresh_invoice_history(self):
        self._compute_invoice_history_sql()
        # Set in SQL, like the history itself: the cron refreshes every product at once.
        now = fields.Datetime.now()
        if self.ids:
            query = SQL(
                "UPDATE product_template SET last_invoice_history_computed = %s WHERE id IN %s", now, tuple(self.ids)
            )
        else:
            query = SQL("UPDATE product_template SET last_invoice_history_computed = %s", now)
        self.env.cr.execute(query)
        self.env["product.template"].invalidate_model(["last_invoice_history_computed"])

    def _compute_invoice_history_sql(self):
        """Rebuild the yearly net quantities invoiced, in the unit of the product.

        Same rules as ``account.invoice.report``: credit notes are subtracted from the
        quantity of their own side (customer or vendor) and the line quantity is converted
        to the unit of measure of the product.
        """
        template_ids = self.ids
        if template_ids:
            self.env.cr.execute(SQL("DELETE FROM product_invoice_history WHERE template_id IN %s", tuple(template_ids)))
            template_filter = SQL("pp.product_tmpl_id IN %s AND", tuple(template_ids))
        else:
            self.env.cr.execute(SQL("DELETE FROM product_invoice_history"))
            template_filter = SQL("")
        self.env.cr.execute(
            SQL(
                """
                INSERT INTO product_invoice_history (template_id, year, qty_in, qty_out)
                SELECT
                    pp.product_tmpl_id AS template_id,
                    EXTRACT(YEAR FROM aml.date) AS year,
                    SUM(CASE WHEN am.move_type IN ('in_invoice', 'in_refund') THEN
                        aml.quantity * (CASE WHEN am.move_type = 'in_refund' THEN -1 ELSE 1 END)
                        * COALESCE(uom_line.factor, 1) / NULLIF(COALESCE(uom_tmpl.factor, 1), 0.0)
                        ELSE 0 END) AS qty_in,
                    SUM(CASE WHEN am.move_type IN ('out_invoice', 'out_refund') THEN
                        aml.quantity * (CASE WHEN am.move_type = 'out_refund' THEN -1 ELSE 1 END)
                        * COALESCE(uom_line.factor, 1) / NULLIF(COALESCE(uom_tmpl.factor, 1), 0.0)
                        ELSE 0 END) AS qty_out
                FROM account_move_line aml
                JOIN account_move am ON aml.move_id = am.id
                JOIN product_product pp ON aml.product_id = pp.id
                JOIN product_template pt ON pt.id = pp.product_tmpl_id
                LEFT JOIN uom_uom uom_line ON uom_line.id = aml.product_uom_id
                LEFT JOIN uom_uom uom_tmpl ON uom_tmpl.id = pt.uom_id
                WHERE %s (am.state = 'posted' OR am.payment_state = 'invoicing_legacy')
                GROUP BY pp.product_tmpl_id, year
                """,
                template_filter,
            )
        )

    def _cron_invoice_history(self):
        self.refresh_invoice_history()

    def action_view_invoice(self):
        return self.product_variant_ids._action_view_invoice_analysis()


class ProductProduct(models.Model):
    _inherit = "product.product"

    def refresh_invoice_history(self):
        return self.product_tmpl_id.refresh_invoice_history()

    def action_view_invoice(self):
        return self._action_view_invoice_analysis()

    def _action_view_invoice_analysis(self):
        """Open Invoice Analysis on the sales invoices of these products, by year and move type."""
        action = self.env["ir.actions.actions"]._for_xml_id("account.action_account_invoice_report_all")
        action["context"] = {
            "search_default_current": 1,
            "group_by": ["invoice_date:year"],
            "pivot_measures": ["quantity", "price_subtotal"],
            "pivot_column_groupby": ["move_type"],
            "graph_measure": "quantity",
            "search_disable_custom_filters": True,
        }
        action["domain"] = [
            ("move_type", "in", ["out_invoice", "out_refund"]),
            ("product_id", "in", self.ids),
        ]
        return action
