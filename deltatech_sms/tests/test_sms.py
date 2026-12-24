# © 2025 Deltatech
# See README.rst file on addons root folder for license details

from unittest.mock import patch

import requests

from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase, new_test_user
from odoo.tools import mute_logger

IAP_LOGGER = "odoo.addons.deltatech_sms.models.iap"
API_LOGGER = "odoo.addons.deltatech_sms.models.sms_api"


class TestDeltatechSms(TransactionCase):
    def setUp(self):
        super().setUp()
        # Create two sms with the same body to exercise grouping by body
        self.sms1 = self.env["sms.sms"].create(
            {
                "number": "+40111111111",
                "body": "Hello",
            }
        )
        self.sms2 = self.env["sms.sms"].create(
            {
                "number": "+40222222222",
                "body": "Hello",
            }
        )

    def _patch_send_batch(self, side_effect=None, results=None):
        """Patch SmsApi._send_sms_batch in the sms_sms module's namespace."""
        import importlib

        module = importlib.import_module("odoo.addons.deltatech_sms.models.sms_sms")
        if side_effect is not None:
            return patch.object(module.SmsApi, "_send_sms_batch", side_effect=side_effect)
        return patch.object(module.SmsApi, "_send_sms_batch", return_value=results or [])

    def test_send_success_and_error_handling(self):
        # Prepare mixed results: one success, one server_error
        results = [
            {"uuid": self.sms1.uuid, "state": "success"},
            {"uuid": self.sms2.uuid, "state": "server_error"},
        ]
        with self._patch_send_batch(results=results):
            # unlink_sent=True (default) -> success gets to_delete True
            # unlink_failed=False (default) -> errors are not deleted
            (self.sms1 | self.sms2)._send()
        s1 = self.sms1.sudo().browse(self.sms1.id)
        s2 = self.sms2.sudo().browse(self.sms2.id)
        self.assertNotEqual(s1.state, "error")
        self.assertTrue(s1.to_delete, "Sent SMS should be marked for deletion by default")
        self.assertEqual(s2.state, "error")
        self.assertFalse(s2.to_delete, "Failed SMS should not be deleted by default")

    def test_send_exception_marks_error_without_raising(self):
        with self._patch_send_batch(side_effect=Exception("boom")):
            (self.sms1 | self.sms2)._send(raise_exception=False)
        s1 = self.sms1.sudo().browse(self.sms1.id)
        s2 = self.sms2.sudo().browse(self.sms2.id)
        self.assertEqual(s1.state, "error")
        self.assertEqual(s2.state, "error")

    def test_smsapi_contact_iap_basic_mapping(self):
        # Build params similar to sms tools API
        params = {
            "messages": [
                {
                    "content": "Hi",
                    "numbers": [
                        {"number": "+401", "uuid": "u1"},
                        {"number": "+402", "uuid": "u2"},
                    ],
                }
            ]
        }

        import importlib

        SmsApi = importlib.import_module("odoo.addons.deltatech_sms.models.sms_api").SmsApi

        class FakeAccount:
            def sudo(self):
                return self

            def send_sms(self, number, content):
                if number == "+401":
                    return {"status": 200, "message": "OK"}
                return {"status": 500, "message": "ERR"}

        # Provide a fake env for SmsApi to avoid patching read-only model attributes
        class FakeIapModel:
            def get(self, _key):
                return FakeAccount()

        class FakeEnv(dict):
            def __getitem__(self, item):
                if item == "iap.account":
                    return FakeIapModel()
                return dict.__getitem__(self, item)

        api = SmsApi(self.env)
        api.env = FakeEnv()
        res = api._contact_iap("/api/sms/3/send", params)
        # Expect two results with mapped states
        self.assertEqual(len(res), 2)
        states = {r["uuid"]: r["state"] for r in res}
        self.assertEqual(states["u1"], "success")
        self.assertEqual(states["u2"], "server_error")
        reasons = {r["uuid"]: r.get("failure_reason") for r in res}
        self.assertEqual(reasons["u2"], "ERR")
        self.assertNotIn("error", res[1])

    def test_smsapi_contact_iap_other_endpoint_delegates(self):
        import importlib

        from odoo.addons.sms.tools.sms_api import SmsApi as BaseSmsApi

        SmsApi = importlib.import_module("odoo.addons.deltatech_sms.models.sms_api").SmsApi
        with patch.object(BaseSmsApi, "_contact_iap", return_value={"ok": 1}) as sup:
            res = SmsApi(self.env)._contact_iap("/api/sms/1/account/create", {"x": 1})
        self.assertEqual(res, {"ok": 1})
        sup.assert_called_once()

    def test_smsapi_two_numbers_first_fails(self):
        import importlib

        SmsApi = importlib.import_module("odoo.addons.deltatech_sms.models.sms_api").SmsApi
        params = {
            "messages": [{"content": "Hi", "numbers": [{"number": "+1", "uuid": "u1"}, {"number": "+2", "uuid": "u2"}]}]
        }
        account_model = type(self.env["iap.account"])
        calls = []

        def fake_send(rec, number, content):
            calls.append((number, content))
            return {"status": 500, "message": b"fail"} if number == "+1" else {"status": 200, "message": "OK"}

        with (
            patch.object(account_model, "send_sms", fake_send),
            patch.object(account_model, "get", return_value=self.env["iap.account"]),
        ):
            res = SmsApi(self.env)._contact_iap("/api/sms/3/send", params)
        self.assertEqual(calls, [("+1", "Hi"), ("+2", "Hi")])
        self.assertEqual(res[0]["failure_reason"], "fail")
        self.assertEqual(res[1]["state"], "success")

    def test_smsapi_bytes_reason_is_decoded(self):
        import importlib

        SmsApi = importlib.import_module("odoo.addons.deltatech_sms.models.sms_api").SmsApi
        params = {"messages": [{"content": "Hi", "numbers": [{"number": "+1", "uuid": "u1"}]}]}
        with (
            patch.object(type(self.env["iap.account"]), "send_sms", return_value={"status": 500, "message": b"fail"}),
            patch.object(type(self.env["iap.account"]), "get", return_value=self.env["iap.account"]),
        ):
            res = SmsApi(self.env)._contact_iap("/api/sms/3/send", params)
        self.assertEqual(res[0]["failure_reason"], "fail")

    def test_failure_reason_reaches_notification(self):
        partner = self.env["res.partner"].create({"name": "T", "phone": "+40111111111"})
        msg = self.env["mail.message"].create({"model": "res.partner", "res_id": partner.id, "body": "x"})
        notif = self.env["mail.notification"].create(
            {
                "mail_message_id": msg.id,
                "res_partner_id": partner.id,
                "notification_type": "sms",
                "sms_id_int": self.sms2.id,
                "notification_status": "ready",
            }
        )
        tracker = self.env["sms.tracker"].create({"sms_uuid": self.sms2.uuid, "mail_notification_id": notif.id})
        self.assertTrue(tracker)
        results = [{"uuid": self.sms2.uuid, "state": "server_error", "failure_reason": "Refused by provider"}]
        with self._patch_send_batch(results=results):
            self.sms2._send()
        self.assertEqual(notif.notification_status, "exception")
        self.assertEqual(notif.failure_reason, "Refused by provider")

    def test_iap_send_sms_4pay_success_and_unidecode(self):
        # Use a non-persisted record to avoid required fields on iap.account
        account = self.env["iap.account"].new(
            {
                "sms_provider": "4pay",
                "sms_secret": "sek",
                "sms_gateway": "GW1",
            }
        )

        # Fake response object for requests.get
        class Resp:
            def __init__(self, content):
                self.content = content

        import importlib

        iap_mod = importlib.import_module("odoo.addons.deltatech_sms.models.iap")
        with patch.object(iap_mod, "requests") as preq:
            # Make .get return OK
            preq.get.return_value = Resp(b"OK queued")
            res = account.send_sms("+401234", "Ăăîșț test")
            self.assertEqual(res.get("status"), 200)
            # Verify unidecoded text is sent to provider
            args, kwargs = preq.get.call_args
            self.assertIn("params", kwargs)
            sent_text = kwargs["params"].get("msg_text")
            # No diacritics should remain in provider payload
            self.assertNotIn("ă", sent_text.lower())
            self.assertNotIn("î", sent_text.lower())
            self.assertNotIn("ș", sent_text.lower())
            self.assertNotIn("ț", sent_text.lower())

    def test_iap_send_sms_4pay_error(self):
        account = self.env["iap.account"].new(
            {
                "sms_provider": "4pay",
                "sms_secret": "sek",
                "sms_gateway": "GW1",
            }
        )

        class Resp:
            def __init__(self, content):
                self.content = content

        import importlib

        iap_mod = importlib.import_module("odoo.addons.deltatech_sms.models.iap")
        with patch.object(iap_mod, "requests") as preq:
            preq.get.return_value = Resp(b"ERROR: no credits")
            with mute_logger(IAP_LOGGER):
                res = account.send_sms("+401234", "Hello")
            self.assertEqual(res.get("status"), 500)
            self.assertIn("ERROR", res.get("message", ""))

    def test_iap_send_sms_wapi_success_and_payload(self):
        account = self.env["iap.account"].new(
            {
                "sms_provider": "wapi",
                "sms_secret": "sek",
                "sms_gateway": "DEV1",
            }
        )

        class Resp:
            def __init__(self, status, payload):
                self.status_code = status
                self._payload = payload

            def json(self):
                return self._payload

        import importlib

        iap_mod = importlib.import_module("odoo.addons.deltatech_sms.models.iap")
        with patch.object(iap_mod, "requests") as preq:
            payload = {"status": 200, "message": "OK"}
            preq.post.return_value = Resp(200, payload)
            res = account.send_sms("+40999", "Ăăîșț test")
            self.assertEqual(res.get("status"), 200)
            # Check payload sent in data
            args, kwargs = preq.post.call_args
            data = kwargs.get("data")
            self.assertEqual(data.get("device"), "DEV1")
            self.assertEqual(data.get("phone"), "+40999")
            # Unidecode applied
            self.assertNotIn("ă", data.get("message").lower())

    def test_iap_send_sms_wapi_error(self):
        account = self.env["iap.account"].new(
            {
                "sms_provider": "wapi",
                "sms_secret": "sek",
                "sms_gateway": "DEV1",
            }
        )

        class Resp:
            def __init__(self, status, content):
                self.status_code = status
                self.content = content

            def json(self):
                return {"status": self.status_code, "message": "ERR"}

        import importlib

        iap_mod = importlib.import_module("odoo.addons.deltatech_sms.models.iap")
        with patch.object(iap_mod, "requests") as preq:
            preq.post.return_value = Resp(500, b"fail")
            res = account.send_sms("+40999", "Hello")
            self.assertEqual(res.get("status"), 500)
            self.assertEqual(res.get("data"), False)
            self.assertEqual(res.get("message"), b"fail")

    def test_iap_send_sms_wapi_non_json_error(self):
        account = self.env["iap.account"].new({"sms_provider": "wapi", "sms_secret": "s", "sms_gateway": "D"})

        class Resp:
            status_code = 502
            content = b"<html>Bad Gateway</html>"

            def json(self):
                raise ValueError("no json")

        import importlib

        iap_mod = importlib.import_module("odoo.addons.deltatech_sms.models.iap")
        with patch.object(iap_mod, "requests") as preq:
            preq.post.return_value = Resp()
            res = account.send_sms("+40999", "Hello")
        self.assertEqual(res["status"], 500)
        self.assertEqual(res["message"], b"<html>Bad Gateway</html>")

    def _create_account(self, provider):
        account = self.env["iap.account"].create({"service_id": self.env.ref("sms.iap_service_sms").id})
        account.write({"sms_provider": provider, "sms_secret": "test-secret", "sms_gateway": "GW1"})
        return account

    def test_secret_hidden_from_internal_user_who_can_still_send(self):
        user = new_test_user(self.env, login="test_sms_user", groups="base.group_user")
        for provider in ("4pay", "wapi"):
            account = self._create_account(provider)
            account_user = account.with_user(user)
            with self.assertRaises(AccessError):
                account_user.read(["sms_secret"])
            with self.assertRaises(AccessError):
                _secret = account_user.sms_secret
            self.env.invalidate_all()
            with patch("odoo.addons.deltatech_sms.models.iap.requests") as preq:
                preq.get.return_value.content = b"OK queued"
                preq.post.return_value.status_code = 200
                preq.post.return_value.json.return_value = {"status": 200, "message": "OK"}
                res = account_user.send_sms("+40999", "Hello")
            self.assertEqual(res["status"], 200)
            if provider == "4pay":
                self.assertEqual(preq.get.call_args.kwargs["params"]["password"], "test-secret")
            else:
                self.assertEqual(preq.post.call_args.kwargs["data"]["secret"], "test-secret")

    def test_connection_error_does_not_leak_url(self):
        url = "https://sms.4pay.ro/smscust/api.send_sms?password=test-secret"
        for provider, method, host in (("4pay", "get", "sms.4pay.ro"), ("wapi", "post", "smswapi.com")):
            account = self._create_account(provider)
            error = requests.exceptions.ConnectTimeout(f"Max retries exceeded with url: {url}")
            with (
                patch.object(requests, method, side_effect=error) as request,
                self.assertLogs(IAP_LOGGER, level="WARNING") as logs,
            ):
                res = account.send_sms("+40999", "Hello")
            self.assertEqual(request.call_args.kwargs["timeout"], 60)
            self.assertEqual(res["status"], 500)
            output = "\n".join(logs.output) + res["message"]
            self.assertIn(host, output)
            self.assertIn("ConnectTimeout", output)
            self.assertNotIn("test-secret", output)
            self.assertNotIn("password", output)

    def test_exception_for_one_recipient_keeps_the_other_results(self):
        sms3 = self.env["sms.sms"].create({"number": "+40333333333", "body": "Hello"})
        sent = []

        def fake_send(rec, number, content):
            if number == self.sms2.number:
                raise RuntimeError("url?password=test-secret")
            sent.append(number)
            return {"status": 200, "message": "OK"}

        account_model = type(self.env["iap.account"])
        with (
            patch.object(account_model, "send_sms", fake_send),
            patch.object(account_model, "get", return_value=self.env["iap.account"]),
            self.assertLogs(API_LOGGER, level="WARNING") as logs,
        ):
            (self.sms1 | self.sms2 | sms3)._send(unlink_sent=False)
        self.assertEqual(sent, [self.sms1.number, sms3.number])
        self.assertEqual(self.sms1.state, "pending")
        self.assertEqual(sms3.state, "pending")
        self.assertEqual(self.sms2.state, "error")
        self.assertEqual(self.sms2.failure_type, "sms_server")
        self.assertNotIn("test-secret", "\n".join(logs.output))
