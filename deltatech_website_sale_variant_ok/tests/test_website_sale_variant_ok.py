# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.fields import Command
from odoo.tests import HttpCase, tagged
from odoo.tests.common import JsonRpcException

from odoo.addons.deltatech_product_variant_ok.tests.test_product_variant_ok import VariantOkCommon


@tagged("post_install", "-at_install")
class TestWebsiteSaleVariantOk(VariantOkCommon, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.template.write({"is_published": True, "list_price": 10})

    def _add(self, product):
        return self.make_jsonrpc_request(
            "/shop/cart/add",
            {"product_template_id": product.product_tmpl_id.id, "product_id": product.id, "quantity": 1},
        )

    def test_cart_refuses_retired_variant(self):
        self.small.variant_sale_ok = False
        self.assertEqual(self._add(self.medium)["cart_quantity"], 1)
        with self.assertRaises(JsonRpcException), self.assertLogs("odoo.http", "WARNING"):
            self._add(self.small)

    def test_page_opens_on_sellable_variant(self):
        self.small.variant_sale_ok = False
        info = self.make_jsonrpc_request(
            "/website_sale/get_combination_info",
            {"product_template_id": self.template.id, "product_id": False, "combination": [], "add_qty": 1},
        )
        self.assertEqual(info["product_id"], self.medium.id)
        info = self.make_jsonrpc_request(
            "/website_sale/get_combination_info",
            {
                "product_template_id": self.template.id,
                "product_id": self.small.id,
                "combination": self.small.product_template_attribute_value_ids.ids,
                "add_qty": 1,
            },
        )
        self.assertFalse(info["is_combination_possible"])
        self.assertEqual(self.url_open(self.template.website_url).status_code, 200)

    def test_product_without_sellable_variant_is_hidden(self):
        self.assertIn("T-shirt", self.url_open("/shop?search=T-shirt").text.split("<main", 1)[1])
        url = self.template.website_url
        self.template.product_variant_ids.variant_sale_ok = False
        self.assertFalse(self.template.sale_ok)
        self.assertNotIn(url, self.url_open("/shop?search=T-shirt").text)

    def test_quantity_of_variant_retired_after_adding(self):
        website = self.env["website"].search([], limit=1)
        order = self.env["sale.order"].create(
            {
                "partner_id": self.env["res.partner"].create({"name": "Visitor"}).id,
                "website_id": website.id,
                "order_line": [Command.create({"product_id": self.small.id, "product_uom_qty": 2})],
            }
        )
        self.small.variant_sale_ok = False
        line = order.order_line
        uom = self.small.uom_id.id
        self.assertEqual(order._verify_updated_quantity(line, self.small.id, 3, uom)[0], 2)
        self.assertEqual(order._verify_updated_quantity(line, self.small.id, 1, uom), (1, ""))
        self.assertEqual(order._verify_updated_quantity(line.browse(), self.small.id, 1, uom)[0], 0)
