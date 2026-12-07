# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import tagged

from odoo.addons.website_sale.tests.common import MockRequest, WebsiteSaleCommon


@tagged("post_install", "-at_install")
class TestWebsitePalletPrice(WebsiteSaleCommon):
    """#4524: prețul pe palet din magazin pe aceeași bază ca prețul unitar afișat."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._enable_pricelists()
        cls.tax = cls.env["account.tax"].create(
            {"name": "Test VAT 20%", "amount": 20.0, "amount_type": "percent", "type_tax_use": "sale"}
        )
        # paletul nu este publicat în magazin, ca în practică
        cls.pallet = cls._create_product(
            name="Test Pallet",
            list_price=20.0,
            website_published=False,
            taxes_id=[Command.set(cls.tax.ids)],
        )
        cls.bricks = cls._create_product(
            name="Test Bricks",
            list_price=5.0,
            pallet_product_id=cls.pallet.id,
            pallet_qty_min=10,
            taxes_id=[Command.set(cls.tax.ids)],
        )
        cls.template = cls.bricks.product_tmpl_id
        cls.pricelist.write(
            {
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "1_product",
                            "product_tmpl_id": cls.template.id,
                            "compute_price": "percentage",
                            "percent_price": 10.0,
                            "min_quantity": 10.0,
                        }
                    )
                ]
            }
        )

    def _website_pallet_price(self, env):
        template = self.template.with_env(env)
        with MockRequest(env, website=self.website.with_env(env), website_sale_current_pl=self.pricelist.id):
            combination_info = template._get_combination_info()
            return template._get_website_pallet_price(combination_info)

    def test_backend_pallet_price_unchanged(self):
        # câmpul din backend rămâne prețul de vânzare brut: 10 × 5 + 20
        self.assertEqual(self.template.pallet_price, 70.0)

    def test_pallet_price_tax_excluded(self):
        self.website.show_line_subtotals_tax_selection = "tax_excluded"
        # 10 × (5 − 10%) + 20
        self.assertAlmostEqual(self._website_pallet_price(self.env), 65.0)

    def test_pallet_price_tax_included(self):
        self.website.show_line_subtotals_tax_selection = "tax_included"
        # 10 × (5 − 10%) × 1,2 + 20 × 1,2
        self.assertAlmostEqual(self._website_pallet_price(self.env), 78.0)

    def test_pallet_price_public_user_unpublished_pallet(self):
        # vizitatorul nu poate citi paletul nepublicat, dar prețul se calculează
        self.website.show_line_subtotals_tax_selection = "tax_included"
        public_env = self.env(user=self.public_user)
        self.assertAlmostEqual(self._website_pallet_price(public_env), 78.0)

    def test_no_pallet_qty(self):
        self.template.pallet_qty_min = 0
        self.assertEqual(self._website_pallet_price(self.env), 0.0)
