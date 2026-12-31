# ©  2015-2019 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.tools import SQL


class AccountInvoiceReport(models.Model):
    _inherit = "account.invoice.report"

    state_id = fields.Many2one("res.country.state", string="Region", readonly=True)
    supplier_id = fields.Many2one("res.partner", string="Default Supplier", readonly=True)
    product_tmpl_id = fields.Many2one("product.template", string="Product Template", readonly=True)

    def _select_list(self, table):
        product_tmpl = table.product_id.product_tmpl_id
        return super()._select_list(table) + [
            SQL("%s AS state_id", table.partner_id.state_id),
            SQL(
                "(SELECT MIN(supplierinfo.partner_id) FROM product_supplierinfo supplierinfo"
                " WHERE supplierinfo.product_tmpl_id = %s) AS supplier_id",
                product_tmpl,
            ),
            SQL("%s AS product_tmpl_id", product_tmpl),
        ]
