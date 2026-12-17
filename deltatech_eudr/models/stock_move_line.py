# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    eudr_hs_code_id = fields.Many2one(related="product_id.eudr_hs_code_id", string="HS heading")
    eudr_statement_ids = fields.Many2many(
        "eudr.statement", string="EUDR statements", compute="_compute_eudr_statement_ids"
    )
    eudr_partner_street = fields.Char(related="picking_partner_id.contact_address", string="Partner address")
    eudr_partner_email = fields.Char(related="picking_partner_id.email", string="Partner e-mail")
    eudr_partner_website = fields.Char(related="picking_partner_id.website", string="Partner website")

    eudr_volume_m3 = fields.Float(string="Volume (m³)", digits=(16, 3), compute="_compute_eudr_volume_m3")

    def _eudr_product_qty(self):
        """Quantity of the line in the unit of measure of the product."""
        self.ensure_one()
        uom = self.product_uom_id or self.product_id.uom_id
        if not uom or uom == self.product_id.uom_id:
            return self.quantity
        return uom._compute_quantity(self.quantity, self.product_id.uom_id, round=False)

    def _eudr_volume_m3(self):
        """Quantity of the line in m³: converted when the unit is a volume unit, otherwise
        quantity x product volume (m³ per unit of the product)."""
        self.ensure_one()
        cubic_meter = self.env.ref("uom.product_uom_cubic_meter", raise_if_not_found=False)
        uom = self.product_uom_id or self.product_id.uom_id
        if cubic_meter and uom and uom._has_common_reference(cubic_meter):
            return uom._compute_quantity(self.quantity, cubic_meter, round=False)
        return self._eudr_product_qty() * self.product_id.volume

    def _compute_eudr_volume_m3(self):
        for line in self:
            line.eudr_volume_m3 = line._eudr_volume_m3() if line.product_id else 0.0

    def _compute_eudr_statement_ids(self):
        for line in self:
            line.eudr_statement_ids = line.lot_id.eudr_all_statement_ids
