# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    notice = fields.Boolean()

    def action_view_invoice(self):
        # fara factura, actiunea standard a comenzii crapa (KeyError pe "context"): nu deschidem nimic
        if self.purchase_id and self.purchase_id.invoice_ids:
            return self.purchase_id.with_context(create_bill=True, notice=self.notice).action_view_invoice()
