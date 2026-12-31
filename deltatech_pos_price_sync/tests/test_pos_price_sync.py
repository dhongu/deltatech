from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosPriceSync(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pos_config = cls.env["pos.config"].create({"name": "Test PRICE_SYNCHRONISATION"})
        cls.pos_config.open_ui()
        cls.pos_config.current_session_id.set_opening_control(0, "")
        cls.product = cls.env["product.product"].create(
            {
                "name": "Price Sync Product",
                "available_in_pos": True,
                "list_price": 10.0,
            }
        )

    def test_list_price_change_notifies_open_session(self):
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.product_tmpl_id.write({"list_price": 25.0})
        notify_mock.assert_called_once()
        name, message = notify_mock.call_args.args
        self.assertEqual(name, "PRICE_SYNCHRONISATION")
        data = message["product.template"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], self.product.product_tmpl_id.id)
        self.assertEqual(data[0]["list_price"], 25.0)

    def test_standard_price_change_notifies_open_session(self):
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.product_tmpl_id.write({"standard_price": 5.0})
        notify_mock.assert_called_once()

    def test_unrelated_field_change_does_not_notify(self):
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.product_tmpl_id.write({"name": "Renamed Product"})
        notify_mock.assert_not_called()

    def test_product_not_available_in_pos_is_not_notified(self):
        other = self.env["product.product"].create({"name": "Not In POS", "available_in_pos": False, "list_price": 5.0})
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            other.product_tmpl_id.write({"list_price": 15.0})
        notify_mock.assert_not_called()

    def test_no_open_session_does_not_notify(self):
        # 20.0: action_pos_session_closing_control was removed, closing goes through close_session_from_ui
        session = self.pos_config.current_session_id
        session.close_session_from_ui()
        self.assertNotEqual(session.state, "opened")
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.product_tmpl_id.write({"list_price": 30.0})
        notify_mock.assert_not_called()

    def test_mixed_shared_and_other_company_batch_notifies_each_company(self):
        """A batch with a shared product and a product of another company must still
        push the shared product to the sessions of the current company (#3415)."""
        company_b = self.env["res.company"].create({"name": "Price Sync Company B"})
        other_company_tmpl = self.env["product.template"].create(
            {
                "name": "Company B Product",
                "available_in_pos": True,
                "list_price": 7.0,
                "company_id": company_b.id,
            }
        )
        shared_tmpl = self.product.product_tmpl_id
        self.assertFalse(shared_tmpl.company_id)
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            (shared_tmpl | other_company_tmpl).sudo().write({"list_price": 40.0})
        notify_mock.assert_called_once()
        data = notify_mock.call_args.args[1]["product.template"]
        self.assertEqual([rec["id"] for rec in data], [shared_tmpl.id])
        self.assertEqual(data[0]["list_price"], 40.0)

    def _open_config_in_company(self, company):
        # No chart of accounts in the new company: skip the default payment methods, which
        # require a bank journal. The price push does not depend on them.
        config = (
            self.env["pos.config"]
            .with_company(company)
            .create({"name": f"POS {company.name}", "payment_method_ids": [(6, 0, [])]})
        )
        self.env["pos.session"].with_company(company).create({"config_id": config.id, "state": "opened"})
        return config

    def test_shared_product_sends_destination_company_cost(self):
        """Each company's POS must receive its own company-dependent cost for a shared
        product, not the cost of the company that saved the new price (#4105)."""
        company_a = self.pos_config.company_id
        company_b = self.env["res.company"].create(
            {"name": "Price Sync Company B", "currency_id": company_a.currency_id.id}
        )
        config_b = self._open_config_in_company(company_b)
        tmpl = self.product.product_tmpl_id
        self.assertFalse(tmpl.company_id)
        tmpl.with_company(company_a).standard_price = 10.0
        tmpl.with_company(company_b).standard_price = 20.0

        payloads = {}

        def capture(config, name, message):
            payloads[config.id] = message["product.template"]

        with patch.object(type(self.pos_config), "_notify", autospec=True, side_effect=capture):
            tmpl.with_company(company_a).write({"list_price": 50.0})

        self.assertEqual(set(payloads), {self.pos_config.id, config_b.id})
        data_a = {rec["id"]: rec for rec in payloads[self.pos_config.id]}[tmpl.id]
        data_b = {rec["id"]: rec for rec in payloads[config_b.id]}[tmpl.id]
        self.assertEqual(data_a["list_price"], 50.0)
        self.assertEqual(data_b["list_price"], 50.0)
        self.assertEqual(data_a["standard_price"], 10.0)
        self.assertEqual(data_b["standard_price"], 20.0)

    def test_writer_without_access_to_other_company_still_saves(self):
        """A user of company A only must still be able to save a shared product's price
        while a POS of company B is open; the push to B must not raise an AccessError."""
        company_a = self.pos_config.company_id
        company_b = self.env["res.company"].create(
            {"name": "Price Sync Company C", "currency_id": company_a.currency_id.id}
        )
        config_b = self._open_config_in_company(company_b)
        groups = self.env.ref("point_of_sale.group_pos_manager") | self.env.ref("product.group_product_manager")
        user_a = self.env["res.users"].create(
            {
                "name": "Price Sync User A",
                "login": "price_sync_user_a",
                "company_id": company_a.id,
                "company_ids": [(6, 0, company_a.ids)],
                "group_ids": [(6, 0, groups.ids)],
            }
        )
        tmpl = self.product.product_tmpl_id
        notified = []
        with patch.object(
            type(self.pos_config), "_notify", autospec=True, side_effect=lambda c, *a: notified.append(c.id)
        ):
            tmpl.with_user(user_a).write({"list_price": 60.0})
        self.assertEqual(tmpl.list_price, 60.0)
        self.assertIn(config_b.id, notified)

    def test_variant_standard_price_write_notifies_open_session(self):
        """A cost written directly on the variant (manual, import, stock valuation) must reach
        the open POS too: standard_price is owned by product.product (#4106)."""
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.write({"standard_price": 15.0})
        notify_mock.assert_called_once()
        name, message = notify_mock.call_args.args
        self.assertEqual(name, "PRICE_SYNCHRONISATION")
        self.assertEqual([rec["id"] for rec in message["product.template"]], [self.product.product_tmpl_id.id])
        variant_data = {rec["id"]: rec for rec in message["product.product"]}
        self.assertEqual(variant_data[self.product.id]["standard_price"], 15.0)

    def test_variant_standard_price_write_sudo_notifies_open_session(self):
        """Stock valuation updates the cost with product.sudo().standard_price = ..."""
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.sudo().standard_price = 16.0
        notify_mock.assert_called_once()

    def test_template_standard_price_write_notifies_once_with_variant_cost(self):
        """The template write reaches the variant through the inverse: one push per POS, not two,
        and it carries the new variant cost used by the order line (#4106)."""
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.product_tmpl_id.write({"standard_price": 17.0})
        notify_mock.assert_called_once()
        message = notify_mock.call_args.args[1]
        self.assertEqual(message["product.template"][0]["standard_price"], 17.0)
        variant_data = {rec["id"]: rec for rec in message["product.product"]}
        self.assertEqual(variant_data[self.product.id]["standard_price"], 17.0)

    def test_variant_unrelated_field_write_does_not_notify(self):
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            self.product.write({"default_code": "PSYNC-1"})
        notify_mock.assert_not_called()

    def test_variant_not_available_in_pos_is_not_notified(self):
        other = self.env["product.product"].create({"name": "Variant Not In POS", "available_in_pos": False})
        with patch.object(type(self.pos_config), "_notify") as notify_mock:
            other.write({"standard_price": 3.0})
        notify_mock.assert_not_called()

    def test_variant_cost_write_sends_destination_company_cost(self):
        """A variant cost saved in company A pushes to each POS the cost of its own company."""
        company_a = self.pos_config.company_id
        company_b = self.env["res.company"].create(
            {"name": "Price Sync Company D", "currency_id": company_a.currency_id.id}
        )
        config_b = self._open_config_in_company(company_b)
        self.product.with_company(company_b).standard_price = 20.0

        payloads = {}

        def capture(config, name, message):
            payloads[config.id] = message

        with patch.object(type(self.pos_config), "_notify", autospec=True, side_effect=capture):
            self.product.with_company(company_a).write({"standard_price": 11.0})

        self.assertEqual(set(payloads), {self.pos_config.id, config_b.id})
        variant_a = {rec["id"]: rec for rec in payloads[self.pos_config.id]["product.product"]}[self.product.id]
        variant_b = {rec["id"]: rec for rec in payloads[config_b.id]["product.product"]}[self.product.id]
        self.assertEqual(variant_a["standard_price"], 11.0)
        self.assertEqual(variant_b["standard_price"], 20.0)
