# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
import json

from odoo import api, fields, models
from odoo.exceptions import ValidationError

ALLOWED_GEOMETRIES = ("Point", "MultiPoint", "Polygon", "MultiPolygon")
POINT_GEOMETRIES = ("Point", "MultiPoint")
# Above this area a plot must be described by a polygon (TRACES GeoJSON rules).
POLYGON_AREA_LIMIT_HA = 4.0


class EudrProductionPlace(models.Model):
    _name = "eudr.production.place"
    _check_company_auto = True
    _description = "EUDR production place (plot of land)"
    _inherit = ["mail.thread"]
    _order = "id desc"

    name = fields.Char(required=True, tracking=True)
    reference = fields.Char(
        help="External reference of the plot, e.g. the SUMAL APV or the forest management unit.",
    )
    producer_id = fields.Many2one("res.partner", string="Producer", tracking=True, check_company=True)
    country_id = fields.Many2one("res.country", string="Country of production", required=True, tracking=True)
    area_ha = fields.Float(string="Area (ha)", digits=(16, 4), tracking=True)
    geojson = fields.Text(
        string="Geolocation (GeoJSON)",
        help="WGS84 coordinates, longitude first. Point, MultiPoint, Polygon or MultiPolygon; "
        "a plot larger than 4 ha must be a polygon.",
    )
    harvest_date_from = fields.Date(string="Harvest from")
    harvest_date_to = fields.Date(string="Harvest to")
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    active = fields.Boolean(default=True)
    lot_ids = fields.Many2many(
        "stock.lot",
        "eudr_lot_production_place_rel",
        "place_id",
        "lot_id",
        string="Lots",
        readonly=True,
        check_company=True,
    )

    @api.model
    def _eudr_geometries(self, data):
        """Return the list of geometry dicts contained in a GeoJSON object."""
        kind = data.get("type") if isinstance(data, dict) else None
        if kind == "FeatureCollection":
            geometries = []
            for feature in data.get("features") or []:
                geometries += self._eudr_geometries(feature)
            return geometries
        if kind == "Feature":
            return self._eudr_geometries(data.get("geometry") or {})
        if kind == "GeometryCollection":
            geometries = []
            for geometry in data.get("geometries") or []:
                geometries += self._eudr_geometries(geometry)
            return geometries
        if kind:
            return [data]
        return []

    @api.constrains("geojson", "area_ha")
    def _check_geojson(self):
        for place in self.filtered("geojson"):
            try:
                data = json.loads(place.geojson)
            except ValueError as e:
                raise ValidationError(
                    self.env._(
                        "Production place %(name)s: the geolocation is not valid JSON (%(error)s).",
                        name=place.name,
                        error=e,
                    )
                ) from e
            geometries = self._eudr_geometries(data)
            if not geometries:
                raise ValidationError(
                    self.env._("Production place %(name)s: the GeoJSON contains no geometry.", name=place.name)
                )
            for geometry in geometries:
                kind = geometry.get("type")
                if kind not in ALLOWED_GEOMETRIES:
                    raise ValidationError(
                        self.env._(
                            "Production place %(name)s: geometry type %(type)s is not accepted by the EU "
                            "information system. Use Point, MultiPoint, Polygon or MultiPolygon.",
                            name=place.name,
                            type=kind,
                        )
                    )
                polygons = []
                if kind == "Polygon":
                    polygons = [geometry.get("coordinates") or []]
                elif kind == "MultiPolygon":
                    polygons = geometry.get("coordinates") or []
                if any(len(rings) > 1 for rings in polygons):
                    raise ValidationError(
                        self.env._("Production place %(name)s: polygons with holes are not accepted.", name=place.name)
                    )
            only_points = all(g.get("type") in POINT_GEOMETRIES for g in geometries)
            if only_points and place.area_ha > POLYGON_AREA_LIMIT_HA:
                raise ValidationError(
                    self.env._(
                        "Production place %(name)s: a plot larger than 4 ha must be described by a polygon, "
                        "not by a point.",
                        name=place.name,
                    )
                )

    @api.constrains("harvest_date_from", "harvest_date_to")
    def _check_harvest_dates(self):
        for place in self:
            if place.harvest_date_from and place.harvest_date_to and place.harvest_date_from > place.harvest_date_to:
                raise ValidationError(
                    self.env._("Production place %(name)s: the harvest period ends before it starts.", name=place.name)
                )
