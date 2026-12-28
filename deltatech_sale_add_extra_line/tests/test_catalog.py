# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import HttpCase, tagged

from odoo.addons.sale.tests.common import SaleCommon


@tagged("post_install", "-at_install")
class TestCatalogExtraLine(HttpCase, SaleCommon):
    """SALEEXTRA-003: the product catalog does not run the onchange of the order form."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.extra_product = cls._create_product(name="Catalog Extra", type="service", list_price=50.0)
        cls.main_product = cls._create_product(
            name="Catalog Main",
            type="service",
            list_price=100.0,
            extra_product_id=cls.extra_product.id,
            extra_percent=10.0,
            extra_qty=2.0,
        )
        cls.other_product = cls._create_product(name="Catalog Other", type="service", list_price=30.0)
        # Odoo 20: SaleCommon no longer creates an empty order; the tests run as the
        # salesman, who only sees their own orders
        cls.order = cls.env["sale.order"].create(
            {"partner_id": cls.partner.id, "user_id": cls._test_user.id, "require_signature": False}
        )

    def setUp(self):
        super().setUp()
        self.authenticate(self.sale_manager.login, self.sale_manager.login)

    def _update_catalog(self, product, quantity, **kwargs):
        result = self.make_jsonrpc_request(
            "/product/catalog/update_order_line_info",
            {
                "res_model": "sale.order",
                "order_id": self.order.id,
                "product_id": product.id,
                "quantity": quantity,
                "child_field": "order_line",
                **kwargs,
            },
        )
        self.order.invalidate_recordset()
        return result.get("price")

    def _lines(self, product):
        return self.order.order_line.filtered(lambda li: li.product_id == product)

    def test_catalog_syncs_extra_line(self):
        price = self._update_catalog(self.main_product, 3)
        main_line = self._lines(self.main_product)
        extra_line = self._lines(self.extra_product)
        self.assertEqual(price, main_line.price_unit)
        self.assertEqual(len(extra_line), 1)
        self.assertTrue(extra_line.is_extra_line)
        self.assertEqual(extra_line.extra_main_line_id, main_line)
        self.assertEqual(extra_line.product_uom_qty, 6)
        self.assertAlmostEqual(extra_line.price_unit, main_line.price_unit * 0.10)

        price = self._update_catalog(self.main_product, 5)
        self.assertEqual(price, main_line.price_unit)
        self.assertEqual(self._lines(self.extra_product), extra_line)
        self.assertEqual(extra_line.product_uom_qty, 10)

        # quantity 0 on a quotation: both lines go, the catalog shows the pricelist price
        price = self._update_catalog(self.main_product, 0)
        self.assertEqual(price, 100.0)
        self.assertFalse(self.order.order_line)

    def test_catalog_quantity_zero_without_line(self):
        self.assertEqual(self._update_catalog(self.main_product, 0), 100.0)
        self.assertFalse(self.order.order_line)

    def test_catalog_product_without_extra(self):
        self.assertEqual(self._update_catalog(self.other_product, 2), 30.0)
        self.assertEqual(self.order.order_line.product_id, self.other_product)

    def test_catalog_extra_line_stays_in_section(self):
        self.order.order_line = [
            Command.create({"display_type": "line_section", "name": "First", "sequence": 10}),
            Command.create({"display_type": "line_section", "name": "Second", "sequence": 11}),
            Command.create({"product_id": self.other_product.id, "sequence": 12}),
        ]
        first = self.order.order_line.filtered(lambda li: li.name == "First")
        second = self.order.order_line.filtered(lambda li: li.name == "Second")
        self._update_catalog(self.main_product, 1, section_id=first.id)
        lines = self.env["sale.order.line"].search([("order_id", "=", self.order.id)])
        self.assertEqual(
            lines.ids,
            (
                first
                + self._lines(self.main_product)
                + self._lines(self.extra_product)
                + second
                + self._lines(self.other_product)
            ).ids,
        )

    def test_catalog_on_confirmed_order(self):
        self._update_catalog(self.main_product, 3)
        self._update_catalog(self.other_product, 1)
        self.order.action_confirm()
        self.main_product.sudo().extra_qty = 7.0
        self.other_product.sudo().extra_product_id = self.extra_product
        extra_line = self._lines(self.extra_product)

        # agreed multiplier; a line confirmed without an extra line does not get one
        self._update_catalog(self.main_product, 4)
        self._update_catalog(self.other_product, 2)
        self.assertEqual(self._lines(self.extra_product), extra_line)
        self.assertEqual(extra_line.product_uom_qty, 8)

        # quantity 0: nothing can be deleted anymore
        self._update_catalog(self.main_product, 0)
        self.assertEqual(self._lines(self.main_product).product_uom_qty, 0)
        self.assertEqual(extra_line.product_uom_qty, 0)
        self._update_catalog(self.main_product, 1)
        self.assertEqual(extra_line.product_uom_qty, 2)

    def test_catalog_adds_product_to_confirmed_order(self):
        self._update_catalog(self.other_product, 1)
        self.order.action_confirm()
        self._update_catalog(self.main_product, 3)
        extra_line = self._lines(self.extra_product)
        self.assertEqual(extra_line.product_uom_qty, 6)
        self.assertEqual(extra_line.state, "sale")
