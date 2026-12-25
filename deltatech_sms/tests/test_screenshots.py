# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO, static/description/).
#
# Niciun apel nu ajunge la furnizor: răspunsurile 4Pay sunt simulate în seed. Datele contului sunt
# fictive, iar secretul este mascat pe formular.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> --without-demo \
#       -i deltatech_sms,contacts,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sms:TestSmsScreenshots --stop-after-init
import unittest
from unittest.mock import Mock, patch

from odoo.tests import tagged
from odoo.tools import mute_logger

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

IAP = "odoo.addons.deltatech_sms.models.iap"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSmsScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sms"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if not cls.env.ref("contacts.action_contacts", raise_if_not_found=False):
            raise unittest.SkipTest("Capturile au nevoie de modulul contacts")
        cls.prepare_ro_company()
        cls.env["iap.account"].search([("service_name", "=", "sms")]).unlink()
        cls.account = cls.env["iap.account"].create(
            {
                "name": "SMS 4Pay",
                "service_id": cls.env.ref("sms.iap_service_sms").id,
                "sms_provider": "4pay",
                "sms_secret": "demo-demo",
                "sms_gateway": "1001",
                # pragul de alertă IAP nu are sens la contul propriu; peste 0 cere destinatari
                "warning_threshold": 0,
            }
        )
        cls.accepted = cls._customer("Ferma Verde SRL", "0722 000 111")
        cls.refused = cls._customer("Agro Prod SRL", "0722 000 222")
        cls._send(cls.accepted, "Comanda dumneavoastră este pregătită pentru livrare.", "OK network=DEMO")
        cls._send(cls.refused, "Comanda dumneavoastră este pregătită pentru livrare.", "ERROR ERROR_DEST_NOT_FOUND")
        cls.notification = cls.env["mail.notification"].search([("res_partner_id", "=", cls.refused.id)])
        cls.env.flush_all()

    @classmethod
    def _customer(cls, name, phone):
        return cls.env["res.partner"].create(
            {"name": name, "phone": phone, "country_id": cls.env.ref("base.ro").id, "lang": "ro_RO"}
        )

    @classmethod
    def _send(cls, partner, body, answer):
        """Trimite din fereastra standard „Trimite SMS”, cu răspunsul furnizorului simulat."""
        composer = (
            cls.env["sms.composer"]
            .with_user(cls.env.ref("base.user_admin"))
            .with_context(
                default_composition_mode="comment", default_res_model="res.partner", default_res_id=partner.id
            )
            .create({"body": body})
        )
        with patch(f"{IAP}.requests.get", return_value=Mock(content=answer.encode())), mute_logger(IAP):
            composer.action_send_sms()

    def _partner_url(self, partner):
        action = self.env.ref("contacts.action_contacts")
        return f"action={action.id}&id={partner.id}&model=res.partner&view_type=form"

    def _settings_url(self, action, model, record=None, view_type="form"):
        menu = self.env.ref("base.menu_administration")
        url = f"action={self.env.ref(action).id}&menu_id={menu.id}&model={model}&view_type={view_type}"
        return f"{url}&id={record.id}" if record else url

    def _shots(self):
        return [
            {
                "url": self._settings_url("iap.iap_account_action", "iap.account", self.account),
                "name": "01_cont_iap_sms.png",
                "highlight": ["div[name='sms_provider']", "div[name='sms_secret']", "div[name='sms_gateway']"],
            },
            {
                "url": self._partner_url(self.accepted),
                "name": "02_trimite_sms.png",
                # butonul SMS al câmpului Telefon apare doar la hover, deci îl apăsăm din JS
                "eval": """async () => {
                    document.querySelector(".o_field_phone [data-icon='chat_bubble']").closest("button, a").click();
                    await new Promise((resolve) => setTimeout(resolve, 2500));
                    const body = document.querySelector(".modal [name='body'] textarea");
                    body.value = "Comanda dumneavoastră este pregătită pentru livrare.";
                    body.dispatchEvent(new Event("input", {bubbles: true}));
                }""",
            },
            {
                "url": self._partner_url(self.accepted),
                "name": "03_sms_acceptat.png",
                "wait": ".o-mail-Message-notification",
                "hide_chatter": False,
                "click_btn": ".o-mail-Message-notification",
                "wait_after": ".o-mail-MessageNotificationPopover",
                "highlight": [".o-mail-MessageNotificationPopover"],
            },
            {
                "url": self._partner_url(self.refused),
                "name": "04_sms_refuzat.png",
                "wait": ".o-mail-Message-notification",
                "hide_chatter": False,
                "click_btn": ".o-mail-Message-notification",
                "wait_after": ".o-mail-MessageNotificationPopover",
                "highlight": [".o-mail-MessageNotificationPopover"],
            },
            {
                "url": self._settings_url("mail.mail_notification_action", "mail.notification", self.notification),
                "name": "05_motiv_refuz.png",
                "highlight": ["div[name='failure_reason']"],
            },
            {
                "url": self._settings_url("sms.sms_sms_action", "sms.sms", view_type="list"),
                "name": "06_coada_sms.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": ["button[name='action_set_outgoing']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.assertEqual(self.notification.failure_reason, "ERROR ERROR_DEST_NOT_FOUND")
        self.capture_screenshots(self._shots(), hide_systray=True)
