# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from lxml import html

from odoo import Command
from odoo.tests import tagged

from odoo.addons.website_sale.tests.common import MockRequest, WebsiteSaleCommon


@tagged("post_install", "-at_install")
class TestProtectedExtraLine(WebsiteSaleCommon):
    """A protected extra line (#4880) is a fixed amount: no price list, no discount, no threshold.

    The hook is `False` by default; each test has a counterpart, or an assertion, on a regular
    extra line, whose behavior does not change.
    """

    _test_user_groups = (
        *WebsiteSaleCommon._test_user_groups,
        "product.group_product_manager",
        "sale.group_discount_per_so_line",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pricelist = cls._enable_pricelists()
        cls.deposit = cls._create_product(
            standard_price=0, name="Test Deposit", type="service", list_price=0.5, taxes_id=False
        )
        cls.env.company.sale_discount_product_id = cls._create_product(
            standard_price=0, name="Test Discount", type="service", list_price=0, taxes_id=False
        )
        cls.drink = cls._create_product(
            standard_price=0, name="Test Drink", list_price=10.0, taxes_id=False, extra_product_id=cls.deposit.id
        )

    def _protect(self):
        deposit = self.deposit
        self.patch(
            self.registry["sale.order.line"],
            "_is_protected_extra_line",
            lambda line: line.is_extra_line and line.product_id == deposit,
        )

    def _set_pricelist_rule(self, **values):
        self.pricelist.item_ids = [Command.clear(), Command.create({"applied_on": "3_global", **values})]

    def _create_order(self, quantity=10):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "pricelist_id": self.pricelist.id,
                "website_id": self.website.id,
                "order_line": [Command.create({"product_id": self.drink.id, "product_uom_qty": quantity})],
            }
        )
        order.order_line.check_extra_product()
        return order

    def _deposit_line(self, order):
        return order.order_line.filtered(lambda li: li.product_id == self.deposit)

    def _drink_line(self, order):
        return order.order_line.filtered(lambda li: li.product_id == self.drink)

    def _apply_discount(self, order, **values):
        self.env["sale.order.discount"].create({"sale_order_id": order.id, **values}).action_apply_discount()

    # price list

    def test_pricelist_percentage(self):
        self._protect()
        self._set_pricelist_rule(compute_price="discount", price_discount=20)
        order = self._create_order()
        line = self._deposit_line(order)
        self.assertEqual((line.price_unit, line.discount, line.price_subtotal), (0.5, 0, 5))
        self.assertEqual(self._drink_line(order).price_subtotal, 80)

    def test_pricelist_formula(self):
        """A rule that hides its discount changes the unit price itself."""
        self._protect()
        self._set_pricelist_rule(compute_price="discount", price_discount=20, price_round=0.1)
        order = self._create_order()
        self.assertEqual(self._deposit_line(order).price_unit, 0.5)
        self.assertEqual(self._drink_line(order).price_unit, 8)

    def test_pricelist_update_prices(self):
        self._protect()
        order = self._create_order()
        self._set_pricelist_rule(compute_price="discount", price_discount=20, price_round=0.1)
        order._recompute_prices()
        self.assertEqual(self._deposit_line(order).price_unit, 0.5)
        self.assertEqual(self._drink_line(order).price_unit, 8)

    def test_pricelist_regular_line(self):
        self._set_pricelist_rule(compute_price="discount", price_discount=20, price_round=0.1)
        self.assertEqual(self._deposit_line(self._create_order()).price_unit, 0.4)

    def test_percent_ignored(self):
        self.drink.extra_percent = 50
        self.assertEqual(self._deposit_line(self._create_order()).price_unit, 5)
        self._protect()
        self.assertEqual(self._deposit_line(self._create_order()).price_unit, 0.5)

    def test_price_decided_by_module(self):
        """The amount another module decides through `_get_extra_price_unit` still applies."""
        self._protect()
        self.patch(self.registry["sale.order.line"], "_get_extra_price_unit", lambda line: 0.75)
        self.assertEqual(self._deposit_line(self._create_order()).price_unit, 0.75)

    # discounts

    def test_discount_per_line(self):
        self._protect()
        order = self._create_order()
        self._apply_discount(order, discount_type="sol_discount", discount_percentage=0.1)
        self.assertEqual(self._deposit_line(order).discount, 0)
        self.assertEqual(self._drink_line(order).discount, 10)

    def test_discount_global(self):
        self._protect()
        order = self._create_order()
        self.assertEqual(order.amount_total, 105)
        self._apply_discount(order, discount_type="so_discount", discount_percentage=0.1)
        self.assertEqual(order.amount_total, 95)

    def test_discount_regular_line(self):
        order = self._create_order()
        self._apply_discount(order, discount_type="so_discount", discount_percentage=0.1)
        self.assertEqual(order.amount_total, 94.5)
        order = self._create_order()
        self._apply_discount(order, discount_type="sol_discount", discount_percentage=0.1)
        self.assertEqual(self._deposit_line(order).discount, 10)

    # free shipping: 100 of drinks and 5 of deposits, threshold 103

    def _create_carrier(self, **values):
        product = self._create_product(
            standard_price=0, name="Test Shipping", type="service", list_price=7, taxes_id=False
        )
        return self._prepare_carrier(product, **values)

    def test_free_shipping(self):
        carrier = self._create_carrier(fixed_price=7, free_over=True, amount=103)
        order = self._create_order()
        self.assertEqual(carrier.rate_shipment(order)["price"], 0, "a regular extra line counts")
        self._protect()
        self.assertEqual(carrier.rate_shipment(order)["price"], 7)
        carrier.amount = 100
        self.assertEqual(carrier.rate_shipment(order)["price"], 0)

    def test_free_shipping_rule(self):
        carrier = self._create_carrier(
            delivery_type="base_on_rule",
            price_rule_ids=[
                Command.create({"variable": "price", "operator": ">=", "max_value": 103, "list_base_price": 0}),
                Command.create({"variable": "price", "operator": "<", "max_value": 103, "list_base_price": 7}),
            ],
        )
        order = self._create_order()
        self.assertEqual(carrier.rate_shipment(order)["price"], 0, "a regular extra line counts")
        self._protect()
        self.assertEqual(carrier.rate_shipment(order)["price"], 7)
        self.assertEqual(carrier._get_price_available(order), 7)

    def test_amount_to_pay_keeps_deposit(self):
        """The express checkout charges `_compute_amount_total_without_delivery`: the deposit stays in it."""
        self._protect()
        self.assertEqual(self._create_order()._compute_amount_total_without_delivery(), 105)

    # eCommerce cart

    def _render_cart(self, order):
        """Return the cart row of the deposit and the one of the drink."""
        with MockRequest(self.env, website=self.website, sale_order_id=order.id):
            content = self.env["ir.ui.view"]._render_template(
                "website_sale.cart_lines",
                {
                    "website_sale_order": order,
                    "website": self.website,
                    "is_view_active": self.website.is_view_active,
                },
            )
        tree = html.fromstring(str(content))
        return [tree.xpath(f"//div[@data-product-id='{product.id}']")[0] for product in (self.deposit, self.drink)]

    def _count_controls(self, row):
        # buttons to delete the line ("Save for later" included) and to change its quantity
        return len(row.xpath(".//*[contains(@class, 'js_delete_product') or @title='Add one']"))

    def test_cart_quantity(self):
        self.assertEqual(self._create_order(3).cart_quantity, 6)
        self._protect()
        order = self._create_order(3)
        self.assertEqual(order.cart_quantity, 3)
        self.assertIn(self._deposit_line(order), order.website_order_line, "the deposit stays visible")

    def test_cart_buttons(self):
        order = self._create_order(3)
        deposit_row, drink_row = self._render_cart(order)
        self.assertTrue(self._count_controls(deposit_row))
        self.assertEqual(self._count_controls(deposit_row), self._count_controls(drink_row))
        self._protect()
        deposit_row, drink_row = self._render_cart(order)
        self.assertFalse(self._count_controls(deposit_row))
        self.assertTrue(self._count_controls(drink_row))
        quantity = deposit_row.xpath(".//input[contains(@class, 'js_quantity')]")
        self.assertTrue(quantity)
        self.assertTrue(all(node.get("readonly") for node in quantity))

    def test_cart_request_on_protected_line(self):
        """A request sent without the buttons does not separate the deposit from its product."""
        self._protect()
        order = self._create_order(3)
        order._cart_update_line_quantity(line_id=self._deposit_line(order).id, quantity=1)
        self.assertEqual(self._deposit_line(order).product_uom_qty, 3)
        order._cart_update_line_quantity(line_id=self._deposit_line(order).id, quantity=0)
        self.assertEqual(self._deposit_line(order).product_uom_qty, 3)
        order._cart_update_line_quantity(line_id=self._drink_line(order).id, quantity=0)
        self.assertFalse(order.order_line)

    def test_reorder(self):
        """The deposit comes back with its product, not as a product of its own."""
        order = self._create_order(3)
        with MockRequest(self.env, website=self.website):
            self.assertTrue(self._deposit_line(order)._is_reorder_allowed())
            self._protect()
            self.assertFalse(self._deposit_line(order)._is_reorder_allowed())
            self.assertTrue(self._drink_line(order)._is_reorder_allowed())
