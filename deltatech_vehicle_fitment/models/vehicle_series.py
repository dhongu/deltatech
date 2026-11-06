# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import api, fields, models
from odoo.tools import SQL


class VehicleSeries(models.Model):
    _name = "vehicle.series"
    _description = "Vehicle Series"
    _order = "brand_id, sequence, name"
    _rec_names_search = ["name", "brand_id.name"]

    name = fields.Char(
        required=True, index="trigram", help="Series or generation, e.g. 6000 - 30, Lexion 400, Golf VIII"
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    brand_id = fields.Many2one("vehicle.brand", required=True, ondelete="cascade", index=True)
    type_id = fields.Many2one("vehicle.type", string="Vehicle Type")
    year_from = fields.Integer()
    year_to = fields.Integer(help="Leave empty while the series is still in production.")
    model_ids = fields.One2many("vehicle.model", "series_id", string="Models")
    product_count = fields.Integer(compute="_compute_product_count")

    _name_uniq = models.Constraint("unique(brand_id, name)", "The series must be unique per brand.")

    @api.depends("name", "brand_id.name")
    def _compute_display_name(self):
        for series in self:
            series.display_name = f"{series.brand_id.name or ''} {series.name or ''}".strip()

    def _compute_product_count(self):
        # One query for all series: the parts linked to the series (or to one of its models)
        # plus the parts linked to the whole brand, each product counted once.
        counts = {}
        if self.ids:
            self.env["vehicle.fitment"].flush_model(["product_tmpl_id", "brand_id", "series_id", "model_id"])
            self.env["product.template"].flush_model(["active"])
            self.env.cr.execute(
                SQL(
                    """
                    SELECT s.id, COUNT(DISTINCT f.product_tmpl_id)
                      FROM vehicle_series s
                      JOIN vehicle_fitment f
                        ON f.series_id = s.id
                        OR (f.brand_id = s.brand_id AND f.series_id IS NULL AND f.model_id IS NULL)
                      JOIN product_template p ON p.id = f.product_tmpl_id AND p.active
                     WHERE s.id IN %s
                  GROUP BY s.id
                    """,
                    tuple(self.ids),
                )
            )
            counts = dict(self.env.cr.fetchall())
        for series in self:
            series.product_count = counts.get(series.id, 0)

    def action_view_products(self):
        self.ensure_one()
        return self.env["product.template"]._vehicle_fitment_products_action(
            [("vehicle_fit_series_id", "in", self.ids)], self.display_name
        )
