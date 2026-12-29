# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from unittest.mock import patch

from lxml import html

from odoo.fields import Command
from odoo.tests import HttpCase, tagged

from odoo.addons.deltatech_website_sale_grid.models import product_template


@tagged("post_install", "-at_install")
class TestWebsiteSaleGrid(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].search([], limit=1)
        cls.website.sale_order_grid = False
        cls.color = cls._create_attribute("Color", ["Red", "Blue"])
        cls.size = cls._create_attribute("Size", ["S", "M", "L"])
        cls.brand = cls._create_attribute("Brand", ["Acme"], create_variant="no_variant")
        cls.template = cls._create_template("Grid T-shirt", cls.color | cls.size | cls.brand)

    @classmethod
    def _create_attribute(cls, name, values, **vals):
        return cls.env["product.attribute"].create(
            {
                "name": name,
                "create_variant": "always",
                "value_ids": [Command.create({"name": value}) for value in values],
                **vals,
            }
        )

    @classmethod
    def _create_template(cls, name, attributes, **vals):
        return cls.env["product.template"].create(
            {
                "name": name,
                "list_price": 100,
                "type": "consu",
                "taxes_id": False,
                "is_published": True,
                "website_order_grid": "grid",
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids.ids)]})
                    for attribute in attributes
                ],
                **vals,
            }
        )

    def _variant(self, *names, template=None):
        return (template or self.template).product_variant_ids.filtered(
            lambda p: set(names) <= set(p.product_template_attribute_value_ids.mapped("name"))
        )

    def _page(self, template=None):
        response = self.url_open((template or self.template).website_url)
        self.assertEqual(response.status_code, 200)
        return html.fromstring(response.text)

    def _cells(self, page):
        """Text of the cells and ids of the variants that can be ordered."""
        table = page.xpath("//div[@id='o_order_grid']//tbody")[0]
        texts = [[" ".join(td.text_content().split()) for td in tr.xpath("td")] for tr in table.xpath("tr")]
        names = table.xpath(".//input/@name")
        return texts, {int(name.removeprefix("grid_qty_")) for name in names}

    def _add(self, quantities, template=None):
        """Submit the grid as the browser does, with the quantities by variant."""
        template = template or self.template
        token = self._page(template).xpath("//form[@id='o_order_grid_form']/input[@name='csrf_token']/@value")[0]
        return self.url_open(
            "/shop/cart/add_grid",
            data={
                "csrf_token": token,
                "product_template_id": template.id,
                **{f"grid_qty_{product.id}": quantity for product, quantity in quantities.items()},
            },
        )

    def _cart_lines(self):
        order = self.env["sale.order"].search([("website_id", "=", self.website.id)], order="id desc", limit=1)
        return order, {line.product_id: line.product_uom_qty for line in order.order_line}

    def test_grid_on_page(self):
        page = self._page()
        self.assertEqual(page.xpath("//div[@id='o_order_grid']//thead//th[@scope='col']/text()"), ["Red", "Blue"])
        self.assertEqual(page.xpath("//div[@id='o_order_grid']//tbody//th/text()"), ["S", "M", "L"])
        self.assertEqual(self._cells(page)[1], set(self.template.product_variant_ids.ids))
        self.assertIn("none", page.xpath("//div[@id='add_to_cart_wrap']/@style")[0])
        # a form nested in another one is dropped by the browsers
        self.assertFalse(page.xpath("//form//form"))

    def test_setting_of_website_and_product(self):
        def has_grid():
            return bool(self._page().xpath("//div[@id='o_order_grid']"))

        self.template.website_order_grid = False
        self.assertFalse(has_grid())
        self.assertFalse(self._page().xpath("//div[@id='add_to_cart_wrap']/@style"))
        self.website.sale_order_grid = True
        self.assertTrue(has_grid())
        self.template.website_order_grid = "selector"
        self.assertFalse(has_grid())

    def test_products_without_grid(self):
        dynamic = self._create_attribute("Dynamic", ["A", "B"], create_variant="dynamic")
        no_variant = self._create_attribute("Option", ["A", "B"], create_variant="no_variant")
        custom = self._create_attribute("Text", ["Standard", "Other"])
        custom.value_ids[1].is_custom = True
        for attributes in (dynamic, no_variant, custom, self.brand):
            with self.subTest(attributes=attributes.mapped("name")):
                template = self._create_template("No grid", attributes)
                self.assertFalse(template._is_website_grid_possible())
                self.assertFalse(self._page(template).xpath("//div[@id='o_order_grid']"))
        with patch.object(product_template, "GRID_COMBINATION_LIMIT", 5):
            self.assertFalse(self.template._is_website_grid_possible())

    def test_single_attribute(self):
        template = self._create_template("Grid Cap", self.size)
        texts, products = self._cells(self._page(template))
        self.assertEqual(len(texts), 1)
        self.assertEqual(products, set(template.product_variant_ids.ids))

    def test_price_by_variant(self):
        self.assertFalse(any(any(row) for row in self._cells(self._page())[0]), "Same price: only on the page")
        self.template.attribute_line_ids.product_template_value_ids.filtered(lambda v: v.name == "L").price_extra = 15
        texts = self._cells(self._page())[0]
        self.assertIn("100.00", texts[0][0])
        self.assertIn("115.00", texts[2][1])

    def test_price_of_pricelist(self):
        self.env.ref("base.group_user")._apply_group(self.env.ref("product.group_product_pricelist"))
        self.env["product.pricelist"].search([]).active = False
        self.env["product.pricelist"].create(
            {
                "name": "Grid",
                "website_id": self.website.id,
                "selectable": True,
                "item_ids": [
                    Command.create(
                        {
                            "applied_on": "0_product_variant",
                            "product_tmpl_id": self.template.id,
                            "product_id": self._variant("Blue", "M").id,
                            "compute_price": "fixed",
                            "fixed_price": 80,
                        }
                    )
                ],
            }
        )
        texts = self._cells(self._page())[0]
        self.assertIn("100.00", texts[1][0])
        self.assertIn("80.00", texts[1][1])

    def test_add_to_cart(self):
        red_s, blue_l = self._variant("Red", "S"), self._variant("Blue", "L")
        response = self._add({red_s: 3, blue_l: 2, self._variant("Red", "M"): "", self._variant("Red", "L"): -4})
        self.assertTrue(response.url.endswith("/shop/cart"))
        order, lines = self._cart_lines()
        self.assertEqual(lines, {red_s: 3, blue_l: 2})
        self.assertEqual(
            order.order_line.product_no_variant_attribute_value_ids.product_attribute_value_id, self.brand.value_ids
        )
        # the quantities are added to the existing lines
        self._add({red_s: 1, self._variant("Red", "M"): 5})
        same_order, lines = self._cart_lines()
        self.assertEqual(same_order, order)
        self.assertEqual(lines, {red_s: 4, blue_l: 2, self._variant("Red", "M"): 5})

    def test_empty_grid(self):
        orders = self.env["sale.order"].search_count([])
        for quantities in ({}, {self._variant("Red", "S"): "abc"}, {self._variant("Red", "S"): 0}):
            response = self._add(quantities)
            self.assertIn("Enter the quantity", response.text)
        self.assertEqual(self.env["sale.order"].search_count([]), orders)

    def test_unavailable_variants(self):
        archived, excluded, sold = self._variant("Red", "S"), self._variant("Blue", "S"), self._variant("Red", "M")
        page_before = {archived: 1, excluded: 1, sold: 2}
        values = self.template.attribute_line_ids.product_template_value_ids
        values.filtered(lambda v: v.name == "Blue").excluded_value_ids = values.filtered(lambda v: v.name == "S")
        archived.action_archive()
        texts, products = self._cells(self._page())
        self.assertEqual(texts[0], ["n/a", "n/a"])
        self.assertEqual(len(products), 4)
        # the customer had the page open before the change
        response = self._add(page_before)
        self.assertEqual(self._cart_lines()[1], {sold: 2})
        self.assertIn("Some variants are no longer available", response.text)

    def test_other_product_ignored(self):
        other = self._create_template("Other", self.size)
        product = other.product_variant_ids[0]
        self._add({product: 1, self._variant("Red", "S"): 1})
        self.assertEqual(self._cart_lines()[1], {self._variant("Red", "S"): 1})

    def test_grid_turned_off_or_unpublished(self):
        orders = self.env["sale.order"].search_count([])
        product = self._variant("Red", "S")
        token = self._page().xpath("//form[@id='o_order_grid_form']/input[@name='csrf_token']/@value")[0]
        data = {"csrf_token": token, "product_template_id": self.template.id, f"grid_qty_{product.id}": 1}
        self.template.website_order_grid = "selector"
        self.assertNotIn("/shop/cart", self.url_open("/shop/cart/add_grid", data=data).url)
        self.template.website_order_grid = "grid"
        self.template.is_published = False
        self.assertEqual(self.url_open("/shop/cart/add_grid", data=data).status_code, 403)
        for wrong in ("x", 0):
            data["product_template_id"] = wrong
            self.assertEqual(self.url_open("/shop/cart/add_grid", data=data).status_code, 404)
        self.assertEqual(self.env["sale.order"].search_count([]), orders)

    def test_stock(self):
        if self.env["ir.module.module"]._get("website_sale_stock").state != "installed":
            self.skipTest("website_sale_stock is not installed")
        self.template.write({"is_storable": True, "allow_out_of_stock_order": False})
        product = self._variant("Red", "S")
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.website.company_id.id)], limit=1)
        self.env["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, 3)
        texts, products = self._cells(self._page())
        self.assertEqual(products, {product.id})
        self.assertEqual(texts[0], ["", "Out of stock"])
        response = self._add({product: 5})
        self.assertEqual(self._cart_lines()[1], {product: 3})
        self.assertIn("only 3 are available", response.text)
        # all the stock is in the cart
        self.assertEqual(self._cells(self._page())[0][0], ["Out of stock", "Out of stock"])

    def test_minimum_quantity(self):
        self.template.minimum_quantity = 4
        product = self._variant("Red", "S")
        self._add({product: 1, self._variant("Blue", "S"): 6})
        self.assertEqual(self._cart_lines()[1], {product: 4, self._variant("Blue", "S"): 6})

    def test_partially_paid_cart(self):
        product = self._variant("Red", "S")
        self._add({product: 1})
        with patch.object(self.env.registry["sale.order"], "_is_partially_paid", lambda order: True):
            response = self._add({product: 5})
        self.assertTrue(response.url.endswith("/shop/cart"))
        self.assertEqual(self._cart_lines()[1], {product: 1})

    def test_quantity_multiple(self):
        if "qty_multiple" not in self.env["product.template"]._fields:
            self.skipTest("deltatech_sale_multiple is not installed")
        if self.env["ir.module.module"]._get("deltatech_sale_multiple_website").state != "installed":
            self.skipTest("deltatech_sale_multiple_website is not installed")
        self.template.product_variant_ids.write({"qty_multiple": 6, "qty_minim": 12})
        self._add({self._variant("Red", "S"): 1, self._variant("Blue", "S"): 13})
        self.assertEqual(self._cart_lines()[1], {self._variant("Red", "S"): 12, self._variant("Blue", "S"): 18})

    def test_retired_variant(self):
        product = self._variant("Red", "S")
        if self.env["ir.module.module"]._get("deltatech_website_sale_variant_ok").state != "installed":
            self.skipTest("deltatech_website_sale_variant_ok is not installed")
        product.variant_sale_ok = False
        self.assertNotIn(product.id, self._cells(self._page())[1])
