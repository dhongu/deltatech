# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import re

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPalletProductPage(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # the pallet product is not published: the public product page must still render
        pallet = cls.env["product.product"].create(
            {"name": "TB Pallet", "type": "consu", "list_price": 20.0, "is_published": False}
        )
        cls.bricks = cls.env["product.template"].create(
            {
                "name": "TB Bricks",
                "type": "consu",
                "list_price": 5.0,
                "is_published": True,
                "sale_ok": True,
                "pallet_product_id": pallet.id,
                "pallet_qty_min": 100,
            }
        )

    def test_pallet_quantity_formatted(self):
        # dhongu/deltatech#4522: the pallet quantity was printed as a raw float ("100.0")
        response = self.url_open(self.bricks.website_url)
        self.assertEqual(response.status_code, 200)
        match = re.search(r"When buying\s*<span[^>]*>([^<]*)</span>", response.text)
        self.assertTrue(match, "pallet price line missing on the product page")
        self.assertEqual(match.group(1).strip(), "100")
        self.assertIn("520.00", response.text)  # pallet price: 20 + 100 x 5
