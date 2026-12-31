# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command, fields
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestSellerDiscount(TransactionCase):
    """PURCHASEPRICE-005: the vendor price keeps the negotiated discount (#4104)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.currency = cls.env.company.currency_id
        cls.vendor = cls.env["res.partner"].create({"name": "Discount vendor"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Discount product",
                "type": "consu",
                "uom_id": cls.uom_unit.id,
                "seller_ids": [
                    Command.create(
                        {"partner_id": cls.vendor.id, "price": 100, "discount": 0, "currency_id": cls.currency.id}
                    ),
                ],
            }
        )
        cls.seller = cls.product.seller_ids
        config = cls.env["ir.config_parameter"].sudo()
        config.set_str("purchase.force_price_at_validation", "True")
        config.set_str("purchase.add_supplier_to_product", "False")
        config.set_str("purchase.update_product_price", "False")

    def _create_po(self, price_unit, discount, uom=None, qty=1):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "currency_id": self.currency.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_qty": qty,
                            "uom_id": (uom or self.uom_unit).id,
                        }
                    )
                ],
            }
        )
        order.order_line.write({"price_unit": price_unit, "discount": discount})
        return order

    def _next_quotation_line(self):
        with Form(self.env["purchase.order"]) as po_form:
            po_form.partner_id = self.vendor
            with po_form.order_line.new() as line:
                line.product_id = self.product
            order = po_form.save()
        return order.order_line

    def test_po_confirmation_keeps_discount(self):
        self._create_po(100, 20).button_confirm()
        self.assertAlmostEqual(self.seller.price, 100)
        self.assertAlmostEqual(self.seller.discount, 20)
        line = self._next_quotation_line()
        self.assertAlmostEqual(line.price_unit, 100)
        self.assertAlmostEqual(line.discount, 20)
        self.assertAlmostEqual(line.price_unit_discounted, 80)

    def test_po_confirmation_changes_existing_discount(self):
        self.seller.discount = 10
        self._create_po(100, 5).button_confirm()
        self.assertAlmostEqual(self.seller.discount, 5)
        self._create_po(100, 0).button_confirm()
        self.assertAlmostEqual(self.seller.discount, 0)

    def test_po_confirmation_other_unit_keeps_discount(self):
        # 1200 per dozen = 100 per unit, the discount is a percentage and is not converted
        self._create_po(1200, 20, uom=self.uom_dozen).button_confirm()
        self.assertAlmostEqual(self.seller.price, 100)
        self.assertAlmostEqual(self.seller.discount, 20)

    def test_bill_posting_keeps_discount(self):
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.vendor.id,
                "invoice_date": fields.Date.today(),
                "currency_id": self.currency.id,
                "invoice_line_ids": [Command.create({"product_id": self.product.id, "quantity": 1})],
            }
        )
        bill.invoice_line_ids.write({"price_unit": 90, "discount": 15})
        bill.action_post()
        self.assertEqual(bill.state, "posted")
        self.assertAlmostEqual(self.seller.price, 90)
        self.assertAlmostEqual(self.seller.discount, 15)

    def test_receipt_does_not_apply_discount_twice(self):
        config = self.env["ir.config_parameter"].sudo()
        config.set_str("purchase.force_price_at_validation", "False")
        config.set_str("purchase.update_product_price", "True")
        self.seller.discount = 20
        order = self._create_po(100, 20, qty=5)
        order.button_confirm()
        picking = order.picking_ids
        picking.move_ids.write({"quantity": 5, "picked": True})
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        # the receipt price is net (80): the vendor keeps 100 gross with 20% discount, not 80 with 20%
        self.assertAlmostEqual(self.seller.price, 100)
        self.assertAlmostEqual(self.seller.discount, 20)
        self.assertAlmostEqual(self._next_quotation_line().price_unit_discounted, 80)
