# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.fields import Domain


class VehicleFitment(models.Model):
    _name = "vehicle.fitment"
    _description = "Vehicle Fitment"
    _order = "product_tmpl_id, brand_id, series_id, model_id"

    product_tmpl_id = fields.Many2one(
        "product.template", string="Product", required=True, ondelete="cascade", index=True
    )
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
        "vehicle.series",
        compute="_compute_series_id",
        store=True,
        readonly=False,
        precompute=True,
        domain="[('brand_id', '=?', brand_id)]",
        ondelete="cascade",
        index=True,
    )
    model_id = fields.Many2one(
        "vehicle.model",
        domain="[('brand_id', '=?', brand_id), ('series_id', '=?', series_id)]",
        ondelete="cascade",
        index=True,
    )
    level = fields.Selection(
        [("brand", "Brand"), ("series", "Series"), ("model", "Model")],
        compute="_compute_level",
        store=True,
        help="The most specific level the part was confirmed for. A part that fits a whole series "
        "also fits every model of that series.",
    )
    year_from = fields.Integer(help="Restricts the fitment to vehicles built from this year.")
    year_to = fields.Integer(help="Restricts the fitment to vehicles built until this year.")
    attribute_value_ids = fields.Many2many(
        "vehicle.attribute.value",
        string="Only for",
        help="Restricts the fitment to vehicles with one of these attributes, e.g. a given engine.",
    )
    note = fields.Char(help="e.g. from chassis number X, left side")
    source = fields.Selection(
        [
            ("manual", "Manual"),
            ("import", "Import"),
            ("supplier", "Supplier feed"),
            ("category", "Product category"),
            ("name", "Product name"),
            ("oem", "OEM code"),
            ("ai", "AI suggestion"),
        ],
        default="manual",
        required=True,
        index=True,
    )
    verified = fields.Boolean(help="Confirmed by a person. Imports do not overwrite or remove verified fitments.")

    _fitment_uniq = models.UniqueIndex(
        "(product_tmpl_id, brand_id, COALESCE(series_id, 0), COALESCE(model_id, 0))",
        "The product already has a fitment for this vehicle.",
    )

    @api.depends("model_id", "series_id")
    def _compute_brand_id(self):
        for fitment in self:
            if fitment.model_id:
                fitment.brand_id = fitment.model_id.brand_id
            elif fitment.series_id:
                fitment.brand_id = fitment.series_id.brand_id

    @api.depends("model_id")
    def _compute_series_id(self):
        for fitment in self:
            if fitment.model_id:
                fitment.series_id = fitment.model_id.series_id

    @api.depends("brand_id", "series_id", "model_id")
    def _compute_level(self):
        for fitment in self:
            if fitment.model_id:
                fitment.level = "model"
            elif fitment.series_id:
                fitment.level = "series"
            else:
                fitment.level = "brand"

    @api.constrains("brand_id", "series_id", "model_id")
    def _check_hierarchy(self):
        for fitment in self:
            if fitment.series_id and fitment.series_id.brand_id != fitment.brand_id:
                raise ValidationError(self.env._("The series must belong to the selected brand."))
            if fitment.model_id and (
                fitment.model_id.brand_id != fitment.brand_id or fitment.model_id.series_id != fitment.series_id
            ):
                raise ValidationError(self.env._("The model must belong to the selected brand and series."))

    @api.constrains("year_from", "year_to")
    def _check_years(self):
        for fitment in self:
            if fitment.year_from and fitment.year_to and fitment.year_from > fitment.year_to:
                raise ValidationError(self.env._("The start year must be before the end year."))

    @api.model
    def _domain_for_model(self, vehicle_model):
        """Fitments that match one vehicle model, at model, series or brand level."""
        levels = [Domain("model_id", "=", vehicle_model.id)]
        if vehicle_model.series_id:
            levels.append(Domain("model_id", "=", False) & Domain("series_id", "=", vehicle_model.series_id.id))
        levels.append(
            Domain("model_id", "=", False)
            & Domain("series_id", "=", False)
            & Domain("brand_id", "=", vehicle_model.brand_id.id)
        )
        domain = Domain.OR(levels)
        # The years and attributes of the fitment narrow it down; a model with no years or
        # attributes recorded is not excluded, the customer still sees the part.
        if vehicle_model.year_to:
            domain &= self._no_year("year_from") | Domain("year_from", "<=", vehicle_model.year_to)
        if vehicle_model.year_from:
            domain &= self._no_year("year_to") | Domain("year_to", ">=", vehicle_model.year_from)
        if vehicle_model.attribute_value_ids:
            domain &= Domain("attribute_value_ids", "=", False) | Domain(
                "attribute_value_ids", "in", vehicle_model.attribute_value_ids.ids
            )
        return domain

    @api.model
    def _no_year(self, field_name):
        # an empty year may be stored as NULL (import) or 0 (form)
        return Domain(field_name, "=", False) | Domain(field_name, "=", 0)

    @api.model
    def _domain_for_series(self, series):
        return Domain("series_id", "=", series.id) | (
            Domain("model_id", "=", False)
            & Domain("series_id", "=", False)
            & Domain("brand_id", "=", series.brand_id.id)
        )
