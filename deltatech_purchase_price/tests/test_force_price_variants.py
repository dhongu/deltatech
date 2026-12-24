# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from datetime import timedelta

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestForcePriceVariants(TransactionCase):
    """Issue #4103: the forced price only updates the applicable supplier row."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.currency = cls.env.company.currency_id
        cls.vendor = cls.env["res.partner"].create({"name": "Force price variant vendor"})
        attribute = cls.env["product.attribute"].create(
            {
                "name": "Force price color",
                "value_ids": [(0, 0, {"name": "A"}), (0, 0, {"name": "B"})],
            }
        )
        cls.template = cls.env["product.template"].create(
            {
                "name": "Force price variant product",
                "type": "consu",
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": attribute.id, "value_ids": [(6, 0, attribute.value_ids.ids)]})
                ],
            }
        )
        cls.variant_a, cls.variant_b = cls.template.product_variant_ids
        supplierinfo = cls.env["product.supplierinfo"]
        common = {"partner_id": cls.vendor.id, "currency_id": cls.currency.id, "product_tmpl_id": cls.template.id}
        cls.seller_a = supplierinfo.create({**common, "product_id": cls.variant_a.id, "price": 10})
        cls.seller_b = supplierinfo.create({**common, "product_id": cls.variant_b.id, "price": 30})
        cls.seller_a_100 = supplierinfo.create({**common, "product_id": cls.variant_a.id, "price": 8, "min_qty": 100})
        config = cls.env["ir.config_parameter"].sudo()
        config.set_str("purchase.force_price_at_validation", "True")
        config.set_str("purchase.add_supplier_to_product", "False")

    def _confirm_po(self, product, qty, price_unit):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "currency_id": self.currency.id,
                "order_line": [(0, 0, {"product_id": product.id, "product_qty": qty, "price_unit": price_unit})],
            }
        )
        order.order_line.price_unit = price_unit
        order.button_confirm()
        self.assertEqual(order.state, "purchase")
        return order

    def _post_bill(self, product, qty, price_unit):
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.vendor.id,
                "invoice_date": fields.Date.today(),
                "currency_id": self.currency.id,
                "invoice_line_ids": [(0, 0, {"product_id": product.id, "quantity": qty, "price_unit": price_unit})],
            }
        )
        bill.invoice_line_ids.price_unit = price_unit
        bill.action_post()
        self.assertEqual(bill.state, "posted")
        return bill

    def test_po_keeps_sibling_variant_and_tier(self):
        self._confirm_po(self.variant_a, 1, 12)
        self.assertAlmostEqual(self.seller_a.price, 12)
        self.assertAlmostEqual(self.seller_b.price, 30)
        self.assertAlmostEqual(self.seller_a_100.price, 8)

    def test_po_updates_reached_tier_only(self):
        self._confirm_po(self.variant_a, 150, 7)
        self.assertAlmostEqual(self.seller_a_100.price, 7)
        self.assertAlmostEqual(self.seller_a.price, 10)
        self.assertAlmostEqual(self.seller_b.price, 30)

    def test_po_skips_expired_row(self):
        yesterday = fields.Date.today() - timedelta(days=1)
        self.seller_a.write({"date_start": yesterday - timedelta(days=30), "date_end": yesterday})
        self._confirm_po(self.variant_a, 1, 12)
        self.assertAlmostEqual(self.seller_a.price, 10)
        self.assertAlmostEqual(self.seller_b.price, 30)

    def test_po_skips_other_company_row(self):
        other_company = self.env["res.company"].create({"name": "Force price other company"})
        self.seller_a.company_id = other_company
        self._confirm_po(self.variant_a, 1, 12)
        self.assertAlmostEqual(self.seller_a.price, 10)

    def test_po_prefers_variant_row_over_template_row(self):
        template_row = self.env["product.supplierinfo"].create(
            {
                "partner_id": self.vendor.id,
                "currency_id": self.currency.id,
                "product_tmpl_id": self.template.id,
                "price": 20,
            }
        )
        self._confirm_po(self.variant_a, 1, 12)
        self.assertAlmostEqual(self.seller_a.price, 12)
        self.assertAlmostEqual(template_row.price, 20)

    def test_bill_keeps_sibling_variant_and_tier(self):
        self._post_bill(self.variant_a, 1, 13)
        self.assertAlmostEqual(self.seller_a.price, 13)
        self.assertAlmostEqual(self.seller_b.price, 30)
        self.assertAlmostEqual(self.seller_a_100.price, 8)

    def test_bill_updates_reached_tier_only(self):
        self._post_bill(self.variant_a, 120, 7.5)
        self.assertAlmostEqual(self.seller_a_100.price, 7.5)
        self.assertAlmostEqual(self.seller_a.price, 10)
