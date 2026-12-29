# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def write(self, vals):
        toggled = {}
        if not self.env.context.get("skip_variant_ok_sync"):
            for field_name, template_field in self.env["product.product"]._get_variant_ok_fields().items():
                if template_field in vals:
                    value = bool(vals[template_field])
                    # writing the value the template already has does not touch the retired variants
                    toggled[field_name] = value, self.filtered(lambda t, f=template_field, v=value: t[f] != v)
        res = super().write(vals)
        for field_name, (value, templates) in toggled.items():
            variants = templates.with_context(active_test=False).product_variant_ids
            if variants:
                variants.with_context(skip_variant_ok_sync=True).write({field_name: value})
        return res

    def _get_combination_ok_fields(self):
        """Checkboxes that make a combination impossible when unticked on its variant"""
        return self.env.context.get("variant_ok_fields", ())

    def _is_combination_possible(self, combination, parent_combination=None, ignore_no_variant=False):
        res = super()._is_combination_possible(
            combination, parent_combination=parent_combination, ignore_no_variant=ignore_no_variant
        )
        field_names = self._get_combination_ok_fields()
        if res and field_names:
            return not self._get_variant_for_combination(combination)._filter_retired(*field_names)
        return res

    def _get_attribute_exclusions(self, parent_combination=None, parent_name=None, combination_ids=None):
        res = super()._get_attribute_exclusions(
            parent_combination=parent_combination, parent_name=parent_name, combination_ids=combination_ids
        )
        field_names = self._get_combination_ok_fields()
        if field_names:
            # the selectors grey out the archived combinations: do the same with the retired ones
            retired = {
                tuple(product.product_template_attribute_value_ids.ids)
                for product in self.with_context(active_test=True).product_variant_ids._filter_retired(*field_names)
            }
            res["archived_combinations"] = list({*map(tuple, res["archived_combinations"]), *retired})
        return res
