# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from collections.abc import Iterable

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
    def _search_vehicle_fit(self, comodel, operator, value, fitment_domain):
        """Search products by the vehicle they fit.

        ``fitment_domain(record)`` gives the fitments that match one brand, series or model.
        An empty value (``= False``) means products without any fitment.
        """
        if operator == "any":
            # text typed in the search bar arrives as ("any", [("display_name", "ilike", "7120")])
            records = self.env[comodel].search(Domain(value))
            with_none = False
        elif operator not in ("in", "="):
            return NotImplemented
        else:
            # Odoo 19 passes "in" values as an OrderedSet
            values = list(value) if isinstance(value, Iterable) else [value]
            records = self.env[comodel].browse([v for v in values if v])
            with_none = any(not v for v in values)
        domains = []
        if records:
            fitments = Domain.OR([fitment_domain(record) for record in records])
            domains.append(Domain("vehicle_fitment_ids", "any", fitments))
        if with_none:
            domains.append(Domain("vehicle_fitment_ids", "=", False))
        return Domain.OR(domains) if domains else Domain.FALSE

    def _search_vehicle_fit_brand(self, operator, value):
        return self._search_vehicle_fit(
            "vehicle.brand", operator, value, lambda brand: Domain("brand_id", "=", brand.id)
        )

    def _search_vehicle_fit_series(self, operator, value):
        Fitment = self.env["vehicle.fitment"]
        return self._search_vehicle_fit("vehicle.series", operator, value, Fitment._domain_for_series)

    def _search_vehicle_fit_model(self, operator, value):
        Fitment = self.env["vehicle.fitment"]
        return self._search_vehicle_fit("vehicle.model", operator, value, Fitment._domain_for_model)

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
