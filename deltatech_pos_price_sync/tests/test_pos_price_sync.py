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
        self.pos_config.current_session_id.action_pos_session_closing_control()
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

    def test_other_company_session_receives_its_own_cost_and_taxes(self):
        """A shared product pushed to the session of another company must be read in
        that company: its own cost and only its own taxes, not the writer's (#4655)."""
        company_a = self.env.company
        country = self.env.ref("base.ro")
        company_b = self.env["res.company"].create({"name": "Price Sync Company B", "country_id": country.id})
        taxes = self.env["account.tax"]
        for company, rate in ((company_a, 19.0), (company_b, 9.0)):
            group = self.env["account.tax.group"].create(
                {"name": f"Sync VAT {rate}", "company_id": company.id, "country_id": country.id}
            )
            taxes |= taxes.create(
                {
                    "name": f"Sync VAT {rate}",
                    "amount": rate,
                    "company_id": company.id,
                    "tax_group_id": group.id,
                    "country_id": country.id,
                }
            )
        tax_a, tax_b = taxes
        for journal_type, code in (("bank", "PSBK"), ("sale", "PSSL")):
            self.env["account.journal"].with_company(company_b).create(
                {"name": f"Price Sync {code}", "type": journal_type, "code": code, "company_id": company_b.id}
            )
        config_b = (
            self.env["pos.config"]
            .with_company(company_b)
            .create({"name": "Test PRICE_SYNCHRONISATION B", "company_id": company_b.id})
        )
        self.env["pos.session"].with_company(company_b).create({"config_id": config_b.id, "state": "opened"})
        template = self.product.product_tmpl_id
        template.sudo().write({"taxes_id": [(6, 0, (tax_a | tax_b).ids)]})
        template.with_company(company_a).standard_price = 10.0
        template.with_company(company_b).sudo().standard_price = 20.0

        payloads = {}

        def capture(config, name, message):
            payloads[config.id] = message["product.template"][0]

        with patch.object(type(self.pos_config), "_notify", autospec=True, side_effect=capture):
            template.with_company(company_a).write({"list_price": 50.0})

        self.assertEqual(payloads[self.pos_config.id]["standard_price"], 10.0)
        self.assertEqual(payloads[self.pos_config.id]["taxes_id"], tax_a.ids)
        self.assertEqual(payloads[config_b.id]["standard_price"], 20.0)
        self.assertEqual(payloads[config_b.id]["taxes_id"], tax_b.ids)
