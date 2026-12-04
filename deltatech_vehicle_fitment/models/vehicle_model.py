# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class VehicleModel(models.Model):
    _name = "vehicle.model"
    _description = "Vehicle Model"
    _order = "brand_id, series_id, sequence, name"
    _rec_name = "complete_name"
    _rec_names_search = ("complete_name",)

    name = fields.Char(required=True, help="Model as the customer knows it, e.g. 6230PR, Axial-Flow 7120, 308 III")
    complete_name = fields.Char(compute="_compute_complete_name", store=True, index="trigram")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    brand_id = fields.Many2one(
        "vehicle.brand",
        compute="_compute_brand_id",
        store=True,
        readonly=False,
        precompute=True,
        required=True,
        ondelete="cascade",
        index=True,
    )
    series_id = fields.Many2one(
        "vehicle.series", domain="[('brand_id', '=?', brand_id)]", ondelete="set null", index=True
    )
    type_id = fields.Many2one(
        "vehicle.type",
        string="Vehicle Type",
        compute="_compute_type_id",
        store=True,
        readonly=False,
        precompute=True,
    )
    year_from = fields.Integer()
    year_to = fields.Integer(help="Leave empty while the model is still in production.")
    attribute_value_ids = fields.Many2many(
        "vehicle.attribute.value", string="Attributes", help="e.g. Engine: CDC 8.3, Body type: SUV"
    )
    product_count = fields.Integer(compute="_compute_product_count")

    @api.depends("series_id")
    def _compute_brand_id(self):
        for model in self:
            if model.series_id:
                model.brand_id = model.series_id.brand_id

    @api.depends("series_id")
    def _compute_type_id(self):
        for model in self:
            if model.series_id.type_id and not model.type_id:
                model.type_id = model.series_id.type_id

    @api.depends("name", "brand_id.name", "year_from", "year_to")
    def _compute_complete_name(self):
        for model in self:
            name = f"{model.brand_id.name or ''} {model.name or ''}".strip()
            years = model._get_years_label()
            model.complete_name = f"{name} ({years})" if years else name

    def _get_years_label(self):
        self.ensure_one()
        if not self.year_from and not self.year_to:
            return ""
        return f"{self.year_from or ''}–{self.year_to or ''}"

    @api.constrains("brand_id", "series_id")
    def _check_series_brand(self):
        for model in self:
            if model.series_id and model.series_id.brand_id != model.brand_id:
                raise ValidationError(
                    self.env._(
                        "The series %(series)s does not belong to the brand %(brand)s.",
                        series=model.series_id.name,
                        brand=model.brand_id.name,
                    )
                )

    @api.constrains("year_from", "year_to")
    def _check_years(self):
        for model in self:
            if model.year_from and model.year_to and model.year_from > model.year_to:
                raise ValidationError(self.env._("The start year must be before the end year."))

    def _compute_product_count(self):
        # Shown only on the model form (one record). It reuses the shop search, years and
        # attributes included, so the count always matches the Parts list it opens.
        Product = self.env["product.template"]
        for model in self:
            model.product_count = Product.search_count([("vehicle_fit_model_id", "in", model.ids)]) if model.id else 0

    def action_view_products(self):
        self.ensure_one()
        return self.env["product.template"]._vehicle_fitment_products_action(
            [("vehicle_fit_model_id", "in", self.ids)], self.display_name
        )
