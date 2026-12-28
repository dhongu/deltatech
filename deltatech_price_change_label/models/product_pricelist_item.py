# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models


class ProductPricelistItem(models.Model):
    _inherit = "product.pricelist.item"

    def _get_label_changes(self):
        """One change for each price list, with the products covered by the rules"""
        vals_list = []
        for pricelist, items in self.grouped("pricelist_id").items():
            by_type = items.grouped("applied_on")
            empty = self.browse()
            vals_list.append(
                {
                    "pricelist_ref": pricelist.id,
                    "all_products": "3_global" in by_type,
                    "categ_ids": by_type.get("2_product_category", empty).categ_id.ids,
                    "template_ids": by_type.get("1_product", empty).product_tmpl_id.ids,
                    "product_ids": by_type.get("0_product_variant", empty).product_id.ids,
                }
            )
        return vals_list

    def _trigger_label_dates(self):
        Change = self.env["product.label.change"]
        dates = Change._get_rule_dates(self)
        if dates:
            Change._trigger_cron(dates)

    @api.model_create_multi
    def create(self, vals_list):
        items = super().create(vals_list)
        if items and self.env["product.label.shop"]._is_queue_enabled():
            self.env["product.label.change"]._record_changes(items._get_label_changes())
            items._trigger_label_dates()
        return items

    def write(self, vals):
        enabled = self and self.env["product.label.shop"]._is_queue_enabled()
        # the products that leave the rule change their price too
        changes = self._get_label_changes() if enabled else []
        res = super().write(vals)
        if enabled:
            if {"pricelist_id", "applied_on", "categ_id", "product_tmpl_id", "product_id"} & vals.keys():
                changes += self._get_label_changes()
            self.env["product.label.change"]._record_changes(changes)
            if {"date_start", "date_end"} & vals.keys():
                self._trigger_label_dates()
        return res

    def unlink(self):
        enabled = self and self.env["product.label.shop"]._is_queue_enabled()
        changes = self._get_label_changes() if enabled else []
        res = super().unlink()
        self.env["product.label.change"]._record_changes(changes)
        return res
