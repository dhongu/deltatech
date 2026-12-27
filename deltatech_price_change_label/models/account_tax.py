# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class AccountTax(models.Model):
    _inherit = "account.tax"

    def write(self, vals):
        res = super().write(vals)
        fields_list = {"amount", "amount_type", "price_include_override", "include_base_amount", "children_tax_ids"}
        if fields_list & vals.keys() and any(tax.type_tax_use != "purchase" for tax in self):
            self.env["product.label.change"]._record_changes([{"all_products": True}])
        return res
