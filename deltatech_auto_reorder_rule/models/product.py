# ©  2020 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models

USE_AUTO_TRIGGER_PARAM = "deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules"


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model
    def _get_auto_rule_trigger(self):
        """Trigger of the rules created by this module: manual by default, automatic when the system
        parameter ``deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules`` is enabled."""
        use_auto = self.env["ir.config_parameter"].sudo().get_bool(USE_AUTO_TRIGGER_PARAM)
        return "auto" if use_auto else "manual"

    def create_rule(self):
        # The rules are generated for the company of the product or, for products shared between companies,
        # for the active company (env.company), not for the default company of the user.
        # Reordering rules apply only to storable products (kits and non-stocked goods are skipped).
        trigger = self._get_auto_rule_trigger()
        for record in self.filtered("is_storable"):
            company = record.company_id or self.env.company
            warehouses = self.env["stock.warehouse"].search(
                [("generate_reorder_rules", "=", True), ("company_id", "=", company.id)]
            )
            routes = self.env["stock.route"].search(
                [
                    ("use_this_for_auto_rules", "=", True),
                    ("company_id", "in", [company.id, False]),
                ]
            )
            route = False
            if routes:
                route = routes[0].id
            orderpoint_model = record.env["stock.warehouse.orderpoint"].with_company(company)
            # an existing rule only covers its own location: the other warehouses still get theirs
            rules = orderpoint_model.with_context(active_test=False).search(
                [("product_id", "=", record.id), ("company_id", "=", company.id)]
            )
            values = []
            for warehouse in warehouses:
                location = warehouse.lot_stock_id
                if location.usage == "internal" and location not in rules.location_id:
                    values.append(
                        {
                            "product_id": record.id,
                            "product_min_qty": 0,
                            "product_max_qty": 0,
                            "trigger": trigger,
                            "route_id": route,
                            "location_id": location.id,
                            "company_id": company.id,
                        }
                    )
            if values:
                orderpoint_model.create(values)

            # if not rules and record.type == "product":
            #     record.env["stock.warehouse.orderpoint"].create(
            #         {
            #             "product_id": record.id,
            #             "product_min_qty": 0,
            #             "product_max_qty": 0,
            #             "qty_multiple": 0,
            #         }
            #     )

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        dont_auto_create_rule = (
            self.env["ir.config_parameter"].sudo().get_bool("deltatech_auto_reorder_rule.dont_auto_create_rule")
        )
        if not dont_auto_create_rule:
            products.create_rule()
        return products
