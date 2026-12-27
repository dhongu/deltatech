from odoo import models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _checkout_confirm_allowed(self):
        """Hook for the modules that keep an order as a quotation after checkout, for example until
        the customer or an operator confirms it. Return False to skip the automatic confirmation."""
        self.ensure_one()
        return True
