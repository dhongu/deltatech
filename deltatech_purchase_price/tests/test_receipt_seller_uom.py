# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestReceiptSellerUom(TransactionCase):
    """PURCHASEPRICE-004: the receipt converts the price to the vendor price UoM (#3588)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.currency = cls.env.company.currency_id
        cls.vendor = cls.env["res.partner"].create({"name": "Receipt UoM vendor"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Receipt UoM product",
                "type": "consu",
                "uom_id": cls.uom_unit.id,
                "seller_ids": [
                    (
                        0,
                        0,
                        {
                            "partner_id": cls.vendor.id,
                            "price": 120,
                            "product_uom_id": cls.uom_dozen.id,
                            "currency_id": cls.currency.id,
                        },
                    )
                ],
            }
        )
        cls.seller = cls.product.seller_ids
        cls.env["ir.config_parameter"].sudo().set_param("purchase.update_product_price", "True")

    def _receive(self, qty, price_unit):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "currency_id": self.currency.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_qty": qty,
                            "product_uom_id": self.uom_unit.id,
                            "price_unit": price_unit,
                        },
                    )
                ],
            }
        )
        order.button_confirm()
        picking = order.picking_ids
        picking.move_ids.write({"quantity": qty, "picked": True})
        picking.button_validate()
        return picking

    def test_receipt_keeps_vendor_price_in_vendor_uom(self):
        picking = self._receive(12, 10)
        self.assertEqual(picking.state, "done")
        # 10 per unit = 120 per dozen, the UoM of the vendor price
        self.assertAlmostEqual(self.seller.price, 120)

    def test_receipt_updates_vendor_price_in_vendor_uom(self):
        self._receive(12, 11)
        self.assertAlmostEqual(self.seller.price, 132)
