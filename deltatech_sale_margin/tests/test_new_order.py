# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestNewOrderBelowCost(TransactionCase):
    """Policy "Block the sale", without "Check margin on confirmation only": a new order below cost
    is saved as a quotation, but a seller without the right cannot confirm it (#4925)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.sale_margin_check_mode = "block"
        cls.company.sale_margin_current_cost = False
        cls.params = cls.env["ir.config_parameter"].sudo()
        cls.params.set_param("sale.margin_limit", "0")
        cls.params.set_param("sale.margin_limit_check_validate", "0")
        cls.seller = cls._create_user("new_order_seller")
        cls.manager = cls._create_user(
            "new_order_manager",
            "deltatech_sale_margin.group_sale_below_purchase_price",
            "deltatech_sale_margin.group_sale_below_margin",
        )
        cls.partner = cls.env["res.partner"].create({"name": "New order customer"})
        cls.product = cls._create_product("New order product", 100.0)

    @classmethod
    def _create_user(cls, login, *groups):
        xmlids = ("base.group_user", "sales_team.group_sale_salesman_all_leads", *groups)
        return cls.env["res.users"].create(
            {"name": login, "login": login, "group_ids": [(6, 0, [cls.env.ref(xmlid).id for xmlid in xmlids])]}
        )

    @classmethod
    def _create_product(cls, name, cost, **values):
        return cls.env["product.product"].create(
            {"name": name, "type": "consu", "standard_price": cost, "list_price": 150.0, "taxes_id": False, **values}
        )

    def _line_values(self, price, **values):
        return {"product_id": self.product.id, "product_uom_qty": 1, "price_unit": price, **values}

    def _order(self, price, user=None, context=None, **values):
        env = self.env(user=user or self.seller, context=dict(self.env.context, **(context or {})))
        order = env["sale.order"].create(
            {"partner_id": self.partner.id, "order_line": [(0, 0, self._line_values(price, **values))]}
        )
        # the context of the creation does not follow the order to its confirmation
        return order.with_env(self.env(user=user or self.seller))

    def assertConfirmed(self, order):
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def assertRefused(self, order):
        with self.assertRaises(UserError):
            order.action_confirm()

    # ------------------------------------------------------------- the seller

    def test_new_order_below_cost_is_not_confirmed(self):
        self.assertRefused(self._order(50.0))

    def test_new_order_from_the_form_is_not_confirmed(self):
        form = Form(self.env["sale.order"].with_user(self.seller))
        form.partner_id = self.partner
        with form.order_line.new() as line:
            line.product_id = self.product
        order = form.save()
        self.assertTrue(order.order_line.price_check_pending)
        with self.assertLogs("odoo.tests.form.onchange", "WARNING"), Form(order) as form:
            with form.order_line.new() as line:
                line.product_id = self.product
                line.price_unit = 50.0
        self.assertRefused(order)

    def test_line_added_to_a_quotation_is_not_confirmed(self):
        order = self._order(120.0)
        order.write({"order_line": [(0, 0, self._line_values(50.0))]})
        self.assertRefused(order)

    def test_line_added_to_a_confirmed_order_is_refused(self):
        order = self._order(120.0)
        self.assertConfirmed(order)
        with self.assertRaises(UserError):
            order.write({"order_line": [(0, 0, self._line_values(50.0))]})
        order.write({"order_line": [(0, 0, self._line_values(130.0))]})
        self.assertEqual(len(order.order_line), 2)

    def test_copy_of_an_order_below_cost_is_not_confirmed(self):
        copy = self._order(50.0, user=self.manager).with_user(self.seller).copy()
        self.assertEqual(copy.order_line.price_unit, 50.0)
        self.assertRefused(copy)

    def test_free_line_is_not_confirmed(self):
        self.assertRefused(self._order(0.0))

    def test_margin_limit(self):
        self.params.set_param("sale.margin_limit", "20")
        self.assertRefused(self._order(110.0))
        self.assertConfirmed(self._order(130.0))

    def test_order_above_cost_is_confirmed(self):
        self.assertConfirmed(self._order(120.0))

    def test_corrected_price_is_confirmed(self):
        order = self._order(50.0)
        order.order_line.price_unit = 120.0
        self.assertConfirmed(order)

    def test_cost_increased_after_the_quotation(self):
        """The cost of the day the line was entered counts, whatever the costing method."""
        for method in ("standard", "average"):
            with self.subTest(method=method):
                category = self.env["product.category"].create({"name": method, "property_cost_method": method})
                self.product = self._create_product("Cost increase", 100.0, categ_id=category.id, is_storable=True)
                order = self._order(120.0)
                self.product.standard_price = 140.0
                self.assertConfirmed(order)

    def test_lines_that_are_not_checked(self):
        self.product = self._create_product("Service", 100.0, type="service")
        self.assertConfirmed(self._order(50.0))
        self.product = self._create_product("No cost", 0.0)
        self.assertConfirmed(self._order(0.0))

    def test_other_policies_do_not_block(self):
        for mode in ("warn", "off"):
            with self.subTest(mode=mode):
                self.company.sale_margin_check_mode = mode
                self.assertConfirmed(self._order(50.0))

    def test_seller_cannot_remove_the_mark(self):
        order = self._order(50.0, price_check_pending=False)
        self.assertTrue(order.order_line.price_check_pending)
        with self.assertRaises(AccessError):
            order.order_line.write({"price_check_pending": False})
        with self.assertRaises(AccessError):
            order.write({"order_line": [(1, order.order_line.id, {"price_check_pending": False})]})
        self.assertRefused(order)

    # ------------------------------------------------------------- the manager

    def test_manager_confirms_and_leaves_a_note(self):
        order = self._order(50.0).with_user(self.manager)
        self.assertConfirmed(order)
        self.assertTrue(order.message_ids.filtered(lambda m: "under the purchase price" in (m.body or "")))

    def test_price_accepted_by_the_manager(self):
        """The price entered or changed by a user with the right can be confirmed by the seller."""
        self.assertConfirmed(self._order(50.0, user=self.manager).with_user(self.seller))
        order = self._order(50.0)
        order.order_line.with_user(self.manager).price_unit = 60.0
        self.assertConfirmed(order)

    # ------------------------------------------------------- orders without a seller

    def test_automatic_orders_are_not_blocked(self):
        """The price of a shop or of a marketplace: also when a seller confirms the order by hand."""
        for key in ("website_id", "from_marketplace", "ignore_price_check"):
            with self.subTest(key=key):
                self.assertConfirmed(self._order(50.0, context={key: 1}))

    def test_order_created_by_the_superuser(self):
        order = (
            self.env["sale.order"]
            .with_user(self.seller)
            .sudo()
            .create({"partner_id": self.partner.id, "order_line": [(0, 0, self._line_values(50.0))]})
        )
        self.assertConfirmed(order.sudo(False))

    def test_customer_confirmation_is_not_blocked(self):
        """Signature and online payment confirm as superuser, for the public user."""
        order = self._order(50.0)
        self.assertConfirmed(order.with_user(self.env.ref("base.public_user")).sudo())

    def test_automatic_confirmation_is_not_blocked(self):
        for key in ("website_id", "from_marketplace", "ignore_price_check"):
            with self.subTest(key=key):
                self.assertConfirmed(self._order(50.0).with_context(**{key: 1}))

    def test_automatic_line_on_a_confirmed_order(self):
        order = self._order(120.0)
        self.assertConfirmed(order)
        order.sudo().write({"order_line": [(0, 0, self._line_values(50.0))]})
        # a product delivered without being ordered: quantity and price 0
        order.write({"order_line": [(0, 0, self._line_values(0.0, product_uom_qty=0))]})
        self.assertEqual(len(order.order_line), 3)

    def test_order_made_from_an_invoice(self):
        """The price was decided, and checked, on the invoice."""
        order = self._order(50.0)
        self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "invoice_line_ids": [
                    (0, 0, self._invoice_line_values(sale_line_ids=[(6, 0, order.order_line.ids)])),
                ],
            }
        )
        self.assertConfirmed(order)

    def _invoice_line_values(self, **values):
        return {"product_id": self.product.id, "quantity": 1, "price_unit": 50.0, "tax_ids": False, **values}

    def test_order_settled_in_the_point_of_sale(self):
        """The cashier confirms the order after the customer has paid."""
        if "pos_order_line_ids" not in self.env["sale.order"]._fields:
            self.skipTest("pos_sale is not installed")
        order = self._order(50.0)
        config = self.env["pos.config"].create({"name": "New order POS"})
        session = self.env["pos.session"].create({"config_id": config.id, "user_id": self.env.uid})
        self.env["pos.order"].create(
            {
                "session_id": session.id,
                "partner_id": self.partner.id,
                "amount_tax": 0.0,
                "amount_total": 50.0,
                "amount_paid": 50.0,
                "amount_return": 0.0,
                "lines": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "qty": 1,
                            "price_unit": 50.0,
                            "price_subtotal": 50.0,
                            "price_subtotal_incl": 50.0,
                            "sale_order_origin_id": order.id,
                            "sale_order_line_id": order.order_line.id,
                        },
                    )
                ],
            }
        )
        self.assertConfirmed(order)
