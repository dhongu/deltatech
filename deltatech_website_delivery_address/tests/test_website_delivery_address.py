# ©  2008-2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools.safe_eval import safe_eval

from odoo.addons.website_sale.tests.common import WebsiteSaleCommon


@tagged("post_install", "-at_install")
class TestWebsiteDeliveryAddress(HttpCase, WebsiteSaleCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.portal_user = new_test_user(
            cls.env, login="dt_delivery_portal", groups="base.group_portal", name="Portal Delivery"
        )
        cls.portal_user.partner_id.write(cls.dummy_partner_address_values)
        # the standard checkout preselects the first delivery address of the customer: the
        # default one of the user is another one
        cls.standard_address, cls.delivery_address = cls.env["res.partner"].create(
            [
                {
                    **cls.dummy_partner_address_values,
                    "name": "Shop",
                    "type": "delivery",
                    "street": "9 Main Street",
                    "parent_id": cls.portal_user.partner_id.id,
                },
                {
                    **cls.dummy_partner_address_values,
                    "name": "Warehouse",
                    "type": "delivery",
                    "street": "1 Dock Road",
                    "parent_id": cls.portal_user.partner_id.id,
                },
            ]
        )

    def _add_to_cart(self):
        self.make_jsonrpc_request(
            "/shop/cart/add",
            {"product_template_id": self.product.product_tmpl_id.id, "product_id": self.product.id, "quantity": 1},
        )
        return self.env["sale.order"].search(
            [("partner_id", "=", self.portal_user.partner_id.id), ("website_id", "=", self.website.id)],
            order="id desc",
            limit=1,
        )

    def test_default_delivery_address_preselected(self):
        self.portal_user.sudo().delivery_address_id = self.delivery_address
        self.authenticate(self.portal_user.login, self.portal_user.login)
        order = self._add_to_cart()
        self.assertEqual(order.partner_shipping_id, self.delivery_address)

        response = self.url_open("/shop/checkout")
        self.assertEqual(response.status_code, 200)
        self.assertIn("1 Dock Road", response.text)
        self.assertEqual(order.partner_shipping_id, self.delivery_address)

    def test_without_default_delivery_address(self):
        self.authenticate(self.portal_user.login, self.portal_user.login)
        order = self._add_to_cart()
        self.assertEqual(order.partner_shipping_id, self.standard_address)

    def test_public_visitor_cart(self):
        """The public user has no default delivery address: the anonymous cart is unchanged."""
        self.make_jsonrpc_request(
            "/shop/cart/add",
            {"product_template_id": self.product.product_tmpl_id.id, "product_id": self.product.id, "quantity": 1},
        )
        response = self.url_open("/shop/cart")
        self.assertEqual(response.status_code, 200)

    def test_only_the_addresses_of_the_customer_can_be_chosen(self):
        """The default delivery address is chosen among the contacts of the customer's company."""
        customer, other = (
            self.env["res.partner"]
            .sudo()
            .create([{"name": "Customer SRL", "is_company": True}, {"name": "Other SRL", "is_company": True}])
        )
        contact, address, other_address = (
            self.env["res.partner"]
            .sudo()
            .create(
                [
                    {"name": "Buyer", "parent_id": customer.id},
                    {"name": "Warehouse", "type": "delivery", "parent_id": customer.id},
                    {"name": "Other Warehouse", "type": "delivery", "parent_id": other.id},
                ]
            )
        )
        user = new_test_user(
            self.env, login="dt_delivery_buyer", groups="base.group_portal", partner_id=contact.id, name="Buyer"
        )
        domain = user._fields["delivery_address_id"].get_description(self.env)["domain"]
        self.assertTrue(domain)
        domain = safe_eval(domain, {"commercial_partner_id": user.commercial_partner_id.id})
        allowed = self.env["res.partner"].sudo().search(domain)
        self.assertEqual(allowed, customer | contact | address)
        self.assertNotIn(other_address, allowed)
        # the field of the domain is available to the form view
        arch = self.env["res.users"].sudo().get_view(self.env.ref("base.view_users_form").id, "form")["arch"]
        self.assertIn('name="commercial_partner_id"', arch)
