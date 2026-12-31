# ©  2015-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import fields, models, tools


class StockPickingReport(models.Model):
    _name = "stock.picking.report"
    _description = "Stock picking report"
    _auto = False

    partner_id = fields.Many2one("res.partner", "Partner", readonly=True)
    picking_type_id = fields.Many2one("stock.picking.type", "Picking Type", readonly=True)
    picking_id = fields.Many2one("stock.picking", "Picking", readonly=True)

    picking_type_code = fields.Selection(related="picking_type_id.code", string="Picking Type Code", readonly=True)

    date = fields.Datetime("Date", readonly=True)

    # """
    #
    # invoice_state = fields.Selection([("invoiced", "Invoiced"),
    #                                   ("2binvoiced", "To Be Invoiced"),
    #                                   ("none", "Not Applicable")
    #                                   ], string="Invoice Control", readonly=True)
    # """
    company_id = fields.Many2one("res.company", "Company", readonly=True)

    categ_id = fields.Many2one("product.category", "Category", readonly=True)
    product_id = fields.Many2one("product.product", "Product", readonly=True)
    product_uom = fields.Many2one("uom.uom", "Unit of Measure", required=True)

    location_id = fields.Many2one("stock.location", "Location", readonly=True, index=True)
    location_dest_id = fields.Many2one("stock.location", "Location Destination", readonly=True, index=True)

    product_qty = fields.Float("Quantity", digits="Product UoM", readonly=True)
    price = fields.Float("Price Unit", digits="Account", readonly=True, aggregator="avg")
    amount = fields.Float("Amount", digits="Account", readonly=True)

    commercial_partner_id = fields.Many2one("res.partner", string="Commercial Entity")
    product_weight = fields.Float(string="Weight", digits="Product UoM", readonly=True)

    def _select(self):
        # processed quantity of the move, converted into the product unit
        qty = "(CASE WHEN sm.uom_id = pt.uom_id THEN sm.quantity ELSE sm.quantity * mu.factor / pu.factor END)"
        # incoming (into an internal location) is positive, everything else negative
        sign = "(CASE WHEN sl.usage='internal' THEN 1 ELSE -1 END)"
        # stock.move.value is negative for outgoing moves (is_out): bring it back to a positive value,
        # the sign is then given by the destination, the same as for the quantity
        value = "(CASE WHEN sm.is_out THEN -sm.value ELSE sm.value END)"
        amount = f"COALESCE(SUM({value}), SUM({qty} * sm.price_unit), 0)"
        select_str = f"""
            SELECT min(sm.id) as id, sp.id as picking_id,
            sp.partner_id, rp.commercial_partner_id, sp.picking_type_id,   sp.state, sp.date_done as date,  sp.company_id,
            pt.categ_id, sm.product_id,  pt.uom_id as product_uom,
            sm.location_id,sm.location_dest_id,sl.usage as dest_usage, sum(pt.weight*{qty}) as product_weight,
            {sign} * sum({qty}) as product_qty,

            COALESCE(abs(SUM({value}) / NULLIF(sum({qty}), 0)), avg(sm.price_unit)) as price,
            {sign} * {amount} as amount
        """
        return select_str

    def _from(self):
        from_str = """
            FROM stock_picking as sp
            LEFT JOIN res_partner as rp ON rp.id = sp.partner_id
            LEFT JOIN stock_move as sm ON sp.id = sm.picking_id

            LEFT JOIN product_product as pp ON  sm.product_id = pp.id
            LEFT JOIN product_template as pt ON  pp.product_tmpl_id = pt.id
            LEFT JOIN stock_location sl on sm.location_dest_id = sl.id
            LEFT JOIN uom_uom mu ON mu.id = sm.uom_id
            LEFT JOIN uom_uom pu ON pu.id = pt.uom_id
        """
        return from_str

    def _group_by(self):
        group_by_str = """
            GROUP BY sp.id, sp.partner_id,rp.commercial_partner_id, sp.picking_type_id,   sp.state, sp.date_done,
            sp.company_id,
            pt.categ_id, sm.product_id,  pt.uom_id ,
            sm.location_id,sm.location_dest_id,sl.usage
        """
        return group_by_str

    def _where(self):
        where_str = " WHERE sm.state  = 'done' "
        return where_str

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        # pylint: disable=E8103
        self.env.cr.execute(
            f"""
        CREATE or REPLACE VIEW {self._table} as (
            {self._select()}
            {self._from()}
            {self._where()}
            {self._group_by()}
        )
        """
        )
