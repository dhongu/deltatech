# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import api, fields, models
from odoo.fields import Domain


class ProductTemplate(models.Model):
    _inherit = "product.template"

    vehicle_fitment_ids = fields.One2many("vehicle.fitment", "product_tmpl_id", string="Vehicle Fitments")
    vehicle_fitment_count = fields.Integer(compute="_compute_vehicle_fitment_count")
    vehicle_universal = fields.Boolean(
        string="Fits All Vehicles",
        help="Universal part or consumable, shown for every vehicle the customer selects.",
    )
    vehicle_fit_brand_id = fields.Many2one(
        "vehicle.brand", string="Fits Brand", compute="_compute_vehicle_fit", search="_search_vehicle_fit_brand"
    )
    vehicle_fit_series_id = fields.Many2one(
        "vehicle.series", string="Fits Series", compute="_compute_vehicle_fit", search="_search_vehicle_fit_series"
    )
    vehicle_fit_model_id = fields.Many2one(
        "vehicle.model", string="Fits Model", compute="_compute_vehicle_fit", search="_search_vehicle_fit_model"
    )

    @api.depends("vehicle_fitment_ids")
    def _compute_vehicle_fitment_count(self):
        groups = self.env["vehicle.fitment"]._read_group(
            [("product_tmpl_id", "in", self.ids)], ["product_tmpl_id"], ["__count"]
        )
        counts = {product.id: count for product, count in groups}
        for product in self:
            product.vehicle_fitment_count = counts.get(product.id, 0)

    def _compute_vehicle_fit(self):
        # Search-only fields: they filter products by vehicle, they hold no value.
        self.vehicle_fit_brand_id = False
        self.vehicle_fit_series_id = False
        self.vehicle_fit_model_id = False

    @api.model
    def _vehicle_ids_from_search(self, comodel, operator, value):
        if operator not in ("in", "="):
            return None
        if isinstance(value, int):
            value = [value]
        if isinstance(value, str):
            return self.env[comodel].search([("display_name", "ilike", value)])
        return self.env[comodel].browse([v for v in value if v])

    def _search_vehicle_fit_brand(self, operator, value):
        brands = self._vehicle_ids_from_search("vehicle.brand", operator, value)
        if brands is None:
            return NotImplemented
        return [("vehicle_fitment_ids", "any", [("brand_id", "in", brands.ids)])]

    def _search_vehicle_fit_series(self, operator, value):
        series = self._vehicle_ids_from_search("vehicle.series", operator, value)
        if series is None:
            return NotImplemented
        Fitment = self.env["vehicle.fitment"]
        domain = Domain.OR([Fitment._domain_for_series(s) for s in series]) if series else Domain.FALSE
        return Domain("vehicle_fitment_ids", "any", domain)

    def _search_vehicle_fit_model(self, operator, value):
        vehicle_models = self._vehicle_ids_from_search("vehicle.model", operator, value)
        if vehicle_models is None:
            return NotImplemented
        Fitment = self.env["vehicle.fitment"]
        domain = Domain.OR([Fitment._domain_for_model(m) for m in vehicle_models]) if vehicle_models else Domain.FALSE
        return Domain("vehicle_fitment_ids", "any", domain)

    @api.model
    def _vehicle_domain(self, vehicle_model, include_universal=True):
        """Products that fit a vehicle model; the shop uses it to filter the catalog."""
        domain = Domain("vehicle_fit_model_id", "in", vehicle_model.ids)
        if include_universal:
            domain |= Domain("vehicle_universal", "=", True)
        return domain

    @api.model
    def _vehicle_fitment_products_action(self, domain, name):
        action = self.env["ir.actions.act_window"]._for_xml_id("product.product_template_action_all")
        title = self.env._("Parts for %s", name)
        action.update(
            {
                "name": title,
                # the web client shows display_name as the list title, not name
                "display_name": title,
                "domain": domain,
                "context": {"create": False},
            }
        )
        return action

    def action_view_vehicle_fitments(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("deltatech_vehicle_fitment.action_vehicle_fitment")
        action["domain"] = [("product_tmpl_id", "=", self.id)]
        action["context"] = {"default_product_tmpl_id": self.id}
        return action
