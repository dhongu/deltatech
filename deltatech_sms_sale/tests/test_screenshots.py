# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „SMS la comanda de vânzare" — generate în timpul testelor, pe
# compania „Demo Magazin SRL": în RO pentru fișă și în EN (static/description/en/) pentru
# readme/USAGE.md, plus GIF-ul demo (EN).
#
# Nu se trimite niciun SMS real: apelul către serviciul SMS (IAP) e înlocuit în test de un mock
# care răspunde „trimis", iar pentru numărul clientului fără credit răspunde „credit insuficient".
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sms_sale,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sms_sale:TestSmsSaleScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest
from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

from odoo.addons.sms.tools.sms_api import SmsApi

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

NO_CREDIT_NUMBER = "0733"

SCROLL_TO_SETTING = """async () => {
    const el = document.querySelector('#sale_post_sms');
    if (el) { el.scrollIntoView({block: 'center'}); }
    await new Promise((r) => setTimeout(r, 800));
}"""

# GIF-ul ascunde chatter-ul; aici el e rezultatul fluxului, deci îl readucem și derulăm la mesaj
SHOW_CHATTER = """async () => {
    const style = document.createElement('style');
    style.textContent = 'html body .o-mail-Form-chatter, html body .o-mail-ChatterContainer'
        + '{display: flex !important}';
    document.head.appendChild(style);
    for (let i = 0; i < 30 && !document.querySelector('.o-mail-Message'); i++) {
        await new Promise((r) => setTimeout(r, 200));
    }
    const msg = document.querySelector('.o-mail-Message');
    if (msg) { msg.scrollIntoView({block: 'center'}); }
    await new Promise((r) => setTimeout(r, 800));
}"""

SCROLL_TO_CHATTER = """async () => {
    const msg = document.querySelector('.o-mail-Message');
    if (msg) { msg.scrollIntoView({block: 'center'}); }
    await new Promise((r) => setTimeout(r, 800));
}"""


def _fake_send_sms_batch(self, messages, delivery_reports_url=False):
    """Mock al serviciului SMS: nimic nu pleacă; răspunsul imită IAP."""
    results = []
    for message in messages:
        for number in message["numbers"]:
            no_credit = NO_CREDIT_NUMBER in (number["number"] or "").replace(" ", "")
            results.append({"uuid": number["uuid"], "state": "insufficient_credit" if no_credit else "success"})
    return results


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSmsSaleScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sms_sale"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.startClassPatcher(patch.object(SmsApi, "_send_sms_batch", _fake_send_sms_batch))
        company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        # capturile EN cer limba engleză activă (altfel utilizatorul rămâne în română)
        env["res.lang"]._activate_lang("en_US")
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [Command.link(env.ref("sales_team.group_sale_manager").id)]
        cls.tpl_confirm = env.ref("deltatech_sms_sale.sms_template_data_sale_order_confirm")
        cls.tpl_post = env.ref("deltatech_sms_sale.sms_template_data_sale_order_post")
        company.write(
            {
                "sale_order_sms_confirm": True,
                "sale_order_sms_confirm_template_id": cls.tpl_confirm.id,
                "sale_order_sms_post": True,
                "sale_order_sms_post_template_id": cls.tpl_post.id,
            }
        )
        # textul în română al șabloanelor, scris de consultant la configurare (Pasul 2); fără
        # diacritice, ca un SMS să încapă în 160 de caractere
        cls.tpl_confirm.with_context(lang="ro_RO").write(
            {"body": "{{ object.company_id.name }}: Comanda dvs. {{ object.name }} a fost confirmata. Va multumim!"}
        )
        cls.tpl_post.with_context(lang="ro_RO").write(
            {"body": "{{ object.company_id.name }}: Am primit comanda dvs. {{ object.name }}. Va multumim!"}
        )
        # lista SMS arată doar mesajele seedate
        env["sms.sms"].sudo().search([]).unlink()
        romania = env.ref("base.ro")
        ron = env.ref("base.RON")
        ron.active = True
        pricelist = env["product.pricelist"].create(
            {"name": "Listă standard", "currency_id": ron.id, "company_id": company.id}
        )
        product = env["product.product"].create(
            {
                "name": "Cană ceramică",
                "default_code": "CN-100",
                "type": "consu",
                "list_price": 35.0,
                "taxes_id": [Command.clear()],
            }
        )

        def customer(name, phone, lang="ro_RO"):
            return env["res.partner"].create({"name": name, "phone": phone, "country_id": romania.id, "lang": lang})

        def order(partner, qty):
            # mesajul „Comandă creată" din chatter, în limba capturilor RO
            return (
                env["sale.order"]
                .with_context(lang="ro_RO")
                .create(
                    {
                        "partner_id": partner.id,
                        "company_id": company.id,
                        "pricelist_id": pricelist.id,
                        "note": False,
                        "order_line": [
                            Command.create({"product_id": product.id, "product_uom_qty": qty, "price_unit": 35.0})
                        ],
                    }
                )
            )

        # confirmare din backend: un SMS „confirmată"
        cls.order_backend = order(customer("Mihai Dumitrescu", "0723 456 789"), 2)
        cls.order_backend.action_confirm()
        # confirmare online (semnătură / plată în portal): e-mailul de confirmare declanșează și SMS-ul
        # „plasată", apoi vine SMS-ul „confirmată"
        cls.order_online = order(customer("Elena Radu", "0744 321 654"), 1)
        cls.order_online.with_context(send_email=True).action_confirm()
        # clientul fără credit SMS disponibil: SMS-ul rămâne în eroare
        cls.order_error = order(customer("Andrei Stoica", "0733 987 654"), 3)
        cls.order_error.action_confirm()
        # ofertă de confirmat în GIF (pagina de Apps e în engleză: clientul primește textul englezesc)
        cls.order_draft = order(customer("Ioana Marinescu", "0745 111 222", lang="en_US"), 4)

    def _shots(self):
        settings = self.env.ref("sale.action_sale_config_settings")
        sms_list = self.env.ref("sms.sms_sms_action")
        return [
            {
                "url": f"action={settings.id}&model=res.config.settings&view_type=form",
                "name": "01_setari_sms_comanda.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": SCROLL_TO_SETTING,
                "highlight": ["#sale_post_sms", "#sale_confirmation_sms"],
                "settle": 2000,
            },
            {
                "url": f"id={self.tpl_confirm.id}&model=sms.template&view_type=form",
                "name": "02_sablon_sms_confirmare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='model_id']", "div[name='body']"],
            },
            {
                "url": f"id={self.order_draft.id}&model=sale.order&view_type=form",
                "name": "03_oferta_de_confirmat.png",
                "wait": ".o_form_view",
                "highlight": [".o_statusbar_buttons button[name='action_confirm']:visible", "div[name='partner_id']"],
            },
            {
                "url": f"id={self.order_backend.id}&model=sale.order&view_type=form",
                "name": "04_comanda_sms_confirmare.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "eval": SCROLL_TO_CHATTER,
                "highlight": ".o-mail-Message-contentContainer:has-text('Va multumim')",
            },
            {
                "url": f"id={self.order_online.id}&model=sale.order&view_type=form",
                "name": "05_comanda_online_doua_sms.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "eval": SCROLL_TO_CHATTER,
                "highlight": ".o-mail-Message-contentContainer:has-text('Va multumim')",
            },
            {
                "url": f"action={sms_list.id}&view_type=list",
                "name": "06_lista_sms_eroare.png",
                "wait": ".o_list_view",
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        action = self.env.ref("sale.action_quotations_with_onboarding")
        menu = self.env.ref("sale.sale_menu_root")
        confirm = ".o_statusbar_buttons button[name='action_confirm']:visible"
        return [
            {
                "goto": f"action={action.id}&menu_id={menu.id}&id={self.order_draft.id}&model=sale.order&view_type=form",
                "wait": ".o_form_view",
            },
            {
                "caption": {
                    "ro_RO": "O ofertă pentru un client cu telefon",
                    "en_US": "A quotation for a customer with a phone number",
                }
            },
            {"move": "div[name='partner_id']", "hold": 1500},
            {"caption": {"ro_RO": "Comanda se confirmă", "en_US": "The order is confirmed"}},
            {"click": confirm, "hold": 2000},
            {
                "caption": {
                    "ro_RO": "Clientul primește un SMS de confirmare",
                    "en_US": "The customer gets a confirmation SMS",
                },
                "eval": SHOW_CHATTER,
            },
            {"move": ".o-mail-Message-contentContainer:has-text('has been confirmed')", "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
