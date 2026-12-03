# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import api, fields, models


class VehicleBrand(models.Model):
    _name = "vehicle.brand"
    _description = "Vehicle Brand"
    _order = "sequence, name"

    name = fields.Char(required=True, index="trigram")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    image_128 = fields.Image(max_width=128, max_height=128)
    type_ids = fields.Many2many("vehicle.type", string="Vehicle Types")
    alias_names = fields.Char(
        string="Other Names",
        help="Other spellings of the brand, separated by commas, e.g. CASE-IH, INTERNATIONAL CASE IH. "
        "Used to recognize the brand in category names and imported texts.",
    )
    series_ids = fields.One2many("vehicle.series", "brand_id", string="Series")
    model_ids = fields.One2many("vehicle.model", "brand_id", string="Models")
    model_count = fields.Integer(compute="_compute_model_count")
    product_count = fields.Integer(compute="_compute_product_count")

    _name_uniq = models.Constraint("unique(name)", "The vehicle brand must be unique.")

    @api.depends("model_ids")
    def _compute_model_count(self):
        groups = self.env["vehicle.model"]._read_group([("brand_id", "in", self.ids)], ["brand_id"], ["__count"])
        counts = {brand.id: count for brand, count in groups}
        for brand in self:
            brand.model_count = counts.get(brand.id, 0)

    def _compute_product_count(self):
        # one grouped query for all brands; a product with several fitments on the same brand counts once
        groups = self.env["vehicle.fitment"]._read_group(
            [("brand_id", "in", self.ids), ("product_tmpl_id.active", "=", True)],
            ["brand_id"],
            ["product_tmpl_id:count_distinct"],
        )
        counts = {brand.id: count for brand, count in groups}
        for brand in self:
            brand.product_count = counts.get(brand.id, 0)

    def action_view_models(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("deltatech_vehicle_fitment.action_vehicle_model")
        action["domain"] = [("brand_id", "=", self.id)]
        action["context"] = {"default_brand_id": self.id}
        return action

    def action_view_products(self):
        self.ensure_one()
        return self.env["product.template"]._vehicle_fitment_products_action(
            [("vehicle_fit_brand_id", "in", self.ids)], self.display_name
        )
