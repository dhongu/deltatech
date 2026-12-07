# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command, api, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _name = "purchase.order"
    _inherit = ["purchase.order", "import.lines.mixin"]

    def _import_lines_check(self):
        self.ensure_one()
        if self.state not in ("draft", "sent"):
            raise UserError(self.env._("Lines can be imported only in requests for quotation."))
        return True

    @api.model
    def _import_lines_targets(self):
        return super()._import_lines_targets() + ["price_unit", "discount"]

    @api.model
    def _import_lines_match_keys(self):
        return super()._import_lines_match_keys() + ["vendor_code"]

    def _import_lines_partner(self):
        return self.partner_id

    def _import_lines_company(self):
        return self.company_id

    def _import_lines_product_domain(self):
        return super()._import_lines_product_domain() + [("purchase_ok", "=", True)]

    def _import_lines_find_product(self, match_by, value):
        if match_by != "vendor_code":
            return super()._import_lines_find_product(match_by, value)
        return self._import_lines_find_products(match_by, [value])[value]

    def _import_lines_find_products(self, match_by, values):
        if match_by != "vendor_code":
            return super()._import_lines_find_products(match_by, values)
        values = set(values)
        company = self._import_lines_company()
        domain = [("product_code", "in", list(values)), ("company_id", "in", [company.id, False])]
        if self.partner_id:
            domain.append(("partner_id", "child_of", self.partner_id.commercial_partner_id.id))
        result = dict.fromkeys(values, self.env["product.product"])
        for seller in self.env["product.supplierinfo"].search(domain):
            result[seller.product_code] |= seller.product_id or seller.product_tmpl_id.product_variant_ids
        product_domain = self._import_lines_product_domain()
        return {value: products.filtered_domain(product_domain) for value, products in result.items()}

    def _import_lines_prepare_line(self, row):
        vals = {"product_id": row["product"].id, "product_qty": row["quantity"]}
        if row["uom"]:
            vals["product_uom_id"] = row["uom"].id
        if "price_unit" in row:
            vals["price_unit"] = row["price_unit"]
        if "discount" in row:
            vals["discount"] = row["discount"]
        if row.get("description"):
            vals["name"] = row["description"]
        return vals

    def _import_lines_create(self, rows, wizard):
        self.ensure_one()
        old_lines = self.order_line
        self.write({"order_line": [Command.create(self._import_lines_prepare_line(row)) for row in rows]})
        new_lines = (self.order_line - old_lines).sorted("id")
        self._import_lines_apply_seller_discount(rows, new_lines)

    def _import_lines_apply_seller_discount(self, rows, lines):
        """Apply the discount of the selected vendor line where the file gives none.

        A price or a description from the file is set at create, which keeps Odoo from
        computing the whole group of ``_compute_price_unit_and_date_planned_and_name``,
        the discount included, so the discount is set here as on a line added by hand.
        """
        for row, line in zip(rows, lines, strict=True):
            if "discount" not in row and line.selected_seller_id.discount:
                line.discount = line.selected_seller_id.discount
