# The module itself has no Python code (it is installed on Odoo Online as a data module, where only
# data, static and i18n files are imported); these tests run on Odoo.sh / CI only.
from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools.safe_eval import safe_eval


@tagged("post_install", "-at_install")
class TestIapOnlineRequest(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, login="iap_online_user", groups="base.group_user")
        cls.admin = new_test_user(cls.env, login="iap_online_admin", groups="base.group_system")
        send = cls.env["ir.actions.server"].create(
            {
                "name": "Terrabit: send (test)",
                "model_id": cls.env.ref("deltatech_iap_online.model_x_iap_online_request").id,
                "state": "webhook",
                "webhook_url": "http://localhost:1/iap_online/test?token=test",
                "webhook_field_ids": [
                    Command.set(
                        cls.env["ir.model.fields"]._get("x_iap_online_request", "x_token").ids,
                    )
                ],
            }
        )
        cls.service = cls.env["x_iap_online_service"].create(
            {"x_name": "Test", "x_code": "test", "x_token": "test", "x_send_action_id": send.id}
        )

    def _create(self, user, **values):
        # the webhook is only queued on commit: nothing leaves a test
        vals = {"x_service_id": self.service.id, "x_input": "123", **values}
        return self.env["x_iap_online_request"].with_user(user).create(vals).sudo()

    def test_user_request_is_prepared(self):
        for values in ({"x_kind": "request"}, {"x_kind": "balance"}, {}):
            request = self._create(self.user, **values)
            self.assertEqual(request.x_state, "sent")
            self.assertTrue(request.x_prepared)
            self.assertTrue(request.x_token)
            self.assertTrue(request.x_callback_url)

    def test_user_cannot_set_control_fields(self):
        for values in (
            {"x_state": "sent"},
            {"x_state": "done"},
            {"x_prepared": True},
            {"x_token": "forged"},
            {"x_callback_url": "https://example.com/web/hook/forged"},
            {"x_db_uuid": "forged"},
            {"x_company_vat": "RO1"},
            {"x_company_name": "Forged"},
            {"x_error": "forged"},
            {"x_result": "forged"},
            {"x_cost": 1.0},
            {"x_balance_after": 1.0},
        ):
            with self.subTest(values=values), self.assertRaises(AccessError):
                self._create(self.user, **values)

    def test_user_cannot_register(self):
        with self.assertRaises(AccessError):
            self._create(self.user, x_kind="register")

    def test_admin_registers(self):
        request = self._create(self.admin, x_kind="register")
        self.assertEqual(request.x_state, "sent")
        self.assertEqual(request.x_company_name, self.env.company.name)

    def test_server_usage_entry_is_not_sent(self):
        request = (
            self.env["x_iap_online_request"]
            .with_user(self.user)
            .sudo()
            .create({"x_service_id": self.service.id, "x_state": "done", "x_cost": 2.0})
        )
        self.assertEqual(request.x_state, "done")
        self.assertFalse(request.x_prepared)
        self.assertFalse(request.x_token)

    def test_retry_only_prepared_requests(self):
        prepared = self._create(self.user)
        other = self.env["x_iap_online_request"].create({"x_service_id": self.service.id, "x_state": "sent"})
        domain = self.env.ref("deltatech_iap_online.automation_iap_online_retry").filter_domain
        found = (prepared | other).filtered_domain(safe_eval(domain))
        self.assertEqual(found, prepared)
