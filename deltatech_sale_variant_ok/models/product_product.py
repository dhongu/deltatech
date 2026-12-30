# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _filter_rental_only(self):
        """Products that are rented but not sold (`rent_ok` is defined by the Enterprise module sale_renting)"""
        if "rent_ok" not in self._fields:
            return self.browse()
        return self.filtered(lambda product: product.rent_ok and not product.sale_ok)

    def _filter_retired(self, *field_names):
        # All the variants of a product that is only rented are unticked, but none of them was retired
        rental_only = self._filter_rental_only() if "variant_sale_ok" in field_names else self.browse()
        if not rental_only:
            return super()._filter_retired(*field_names)
        other_fields = [field_name for field_name in field_names if field_name != "variant_sale_ok"]
        return super(ProductProduct, self - rental_only)._filter_retired(*field_names) | super(
            ProductProduct, rental_only
        )._filter_retired(*other_fields)
