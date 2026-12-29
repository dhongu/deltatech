# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class MrpBom(models.Model):
    _inherit = "mrp.bom"

    def _get_vendor_cost_extra(self, product, quantity, options):
        """Same amounts as on a manufacturing order: a fixed overhead and the hourly rates for its duration"""
        result = super()._get_vendor_cost_extra(product, quantity, options)
        # a kit has no manufacturing order of its own
        if not options.get("include_overhead") or self.type == "phantom":
            return result
        hours = quantity / self.product_qty * self.duration
        amounts = [
            (self.env._("Overhead"), self.overhead_amount),
            (self.env._("Utilities"), self.utility_consumption * hours),
            (self.env._("Salaries"), (self.net_salary_rate + self.salary_contributions) * hours),
        ]
        return result + [(f"{name} - {product.display_name}", amount) for name, amount in amounts if amount]
