# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi pentru fișa consultant (RO, static/description/) și pentru readme/USAGE.md
# (EN, static/description/en/), plus GIF-ul demo (EN). Expeditorii și subiectele sunt fictive.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_mail_routing,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_mail_routing:TestMailRoutingScreenshots --stop-after-init \
#       --http-port=8911 --gevent-port=8912
import json
import unittest
from datetime import timedelta
from email.message import EmailMessage
from email.utils import format_datetime

import pytz

from odoo import Command, fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Deschide o acțiune (dialog) peste ecranul curent.
DO_ACTION = """async () => {
    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction(%s);
    await new Promise((r) => setTimeout(r, 2000));
    document.activeElement?.blur();
    window.getSelection().removeAllRanges();
}"""

# Alege „Înregistrare nouă” în asistent și deschide lista „Creează”.
NEW_RECORD = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.modal div[name="mode"] input[data-value="new"]').click();
    await sleep(900);
    const select = document.querySelector('.modal div[name="new_model"] input, .modal div[name="new_model"] select');
    if (select) {
        select.click();
        await sleep(900);
    }
}"""

SCROLL_TO_SETTINGS = """async () => {
    const el = document.querySelector("div[name='mail_routing_keep_unrouted']");
    el.scrollIntoView({block: 'center'});
    await new Promise((r) => setTimeout(r, 800));
}"""

# Capturile și GIF-ul ascund implicit chatter-ul; aici el este subiectul.
SHOW_CHATTER = """
    document.querySelectorAll('style').forEach((s) => {
        s.textContent = s.textContent.replace(
            '.o-mail-Form-chatter, .o-mail-ChatterContainer{display:none !important}', '');
    });
"""


# Scoate focusul (și textul selectat) din câmpul activ la deschiderea dialogului.
BLUR = """async () => {
    document.activeElement?.blur();
    window.getSelection().removeAllRanges();
    await new Promise((r) => setTimeout(r, 500));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestMailRoutingScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_mail_routing"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        # o companie demo cu același nume (din datele demo) ar bloca redenumirea
        cls.env["res.company"].search([("name", "=", "RO Company"), ("id", "!=", cls.env.company.id)]).write(
            {"name": "RO Company (demo)"}
        )
        company = cls.prepare_ro_company(name="RO Company")
        env = cls.env = cls.env(context=dict(cls.env.context, lang="ro_RO", tz="Europe/Bucharest"))
        assert company.currency_id.name == "RON"
        cls.admin = env.ref("base.user_admin")
        cls.admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "tz": "Europe/Bucharest",
                "email": "office@example.ro",
                "group_ids": [Command.link(env.ref("base.group_partner_manager").id)],
            }
        )
        domain = env["mail.alias.domain"].create({"name": "example.com"})
        company.alias_domain_id = domain

        Partner = env["res.partner"]
        cls.client = Partner.create(
            {
                "name": "Atelier Verde SRL",
                "is_company": True,
                "lang": "ro_RO",
                "email": "comenzi@atelierverde.example.com",
                "phone": "+40 264 000 100",
                "street": "Str. Teiului nr. 5",
                "city": "Cluj-Napoca",
                "country_id": env.ref("base.ro").id,
            }
        )
        cls.showroom = Partner.create(
            {
                "name": "Atelier Verde Showroom SRL",
                "is_company": True,
                "lang": "ro_RO",
                "email": "showroom@atelierverde.example.com",
                "city": "Cluj-Napoca",
                "country_id": env.ref("base.ro").id,
            }
        )

        # nota „Contact creat” rămâne în limba setării și ar apărea în română pe capturile EN
        (cls.client | cls.showroom).message_ids.unlink()

        # câteva note pe alte contacte, ca lista „Mesaje” să nu aibă un singur rând
        for name, body in (
            ("Mobila Nord SRL", "Clientul cere livrarea dimineața."),
            ("Cofetăria Luna SRL", "Am trimis fotografiile coletului la transportator."),
        ):
            Partner.create({"name": name, "is_company": True, "lang": "ro_RO"}).with_user(cls.admin).message_post(
                body=body, message_type="comment", subtype_xmlid="mail.mt_note"
            )

        cls.mail_offer = cls._receive(
            1,
            '"Atelier Verde SRL" <comenzi@atelierverde.example.com>',
            "oferte@example.com",
            "Cerere de ofertă pentru mobilier de showroom",
            "Bună ziua,<br/>Vă rugăm să ne trimiteți o ofertă pentru 6 rafturi și 2 mese de prezentare "
            "pentru showroom.<br/>Lista cu dimensiuni este atașată.",
            attachment="lista_dimensiuni.txt",
        )
        cls._receive(
            3,
            '"Ion Stan" <ion.stan@mobilanord.example.com>',
            "catchall@example.com",
            "Întrebare despre termenul de livrare",
            "Bună ziua,<br/>Când ajunge comanda noastră de săptămâna trecută?",
        )
        cls._receive(
            5,
            '"Maria Dinu" <maria.dinu@cofetarialuna.example.com>',
            "reclamatii@example.com",
            "Colet deteriorat la recepție",
            "Bună ziua,<br/>Un colet a ajuns lovit. Vă rog să verificați.",
        )
        cls._receive(
            8,
            '"Contabilitate Delta" <facturi@deltaconstruct.example.com>',
            "catchall@example.com",
            "Confirmare de sold la 30 noiembrie",
            "Bună ziua,<br/>Vă rugăm să confirmați soldul atașat.",
            attachment="confirmare_sold.txt",
        )
        env.flush_all()
        assert len(env["mail.unassigned"].search([])) == 4

        cls.act_unassigned = env.ref("deltatech_mail_routing.mail_unassigned_action").id
        cls.act_messages = env.ref("deltatech_mail_routing.mail_message_action").id
        cls.menu_unassigned = env.ref("deltatech_mail_routing.menu_mail_unassigned").id
        cls.menu_messages = env.ref("deltatech_mail_routing.menu_mail_message").id

    @classmethod
    def _receive(cls, days, sender, to, subject, body, attachment=None):
        """Trimite un e-mail prin gateway-ul standard și întoarce înregistrarea păstrată."""
        now = fields.Datetime.now().replace(hour=8, minute=15, second=0, microsecond=0)
        message = EmailMessage()
        message["From"] = sender
        message["To"] = to
        message["Subject"] = subject
        message["Message-Id"] = f"<capturi-{days}@client.example.com>"
        message["Date"] = format_datetime(pytz.utc.localize(now - timedelta(days=days)))
        message.set_content(f"<p>{body}</p>", subtype="html")
        if attachment:
            message.add_attachment("Raft 120 x 40 cm, masă 160 x 80 cm\n" * 60, filename=attachment)
        cls.env["mail.thread"].message_process(None, message.as_bytes())
        return cls.env["mail.unassigned"].search([("message_id", "=", message["Message-Id"])])

    # ------------------------------------------------------------------
    def _unassigned_url(self, res_id=None):
        url = f"action={self.act_unassigned}&menu_id={self.menu_unassigned}&model=mail.unassigned"
        return f"{url}&view_type=form&id={res_id}" if res_id else f"{url}&view_type=list"

    def _partner_url(self, partner):
        action = self.env.ref("base.action_partner_form").id
        return f"action={action}&model=res.partner&view_type=form&id={partner.id}"

    def _move_wizard(self, message, lang):
        return DO_ACTION % json.dumps(
            {
                "type": "ir.actions.act_window",
                "name": {"ro_RO": "Mutare mesaje", "en_US": "Move Messages"}[lang],
                "res_model": "mail.message.move",
                "views": [[False, "form"]],
                "target": "new",
                "context": {
                    "default_message_ids": message.ids,
                    "default_target_ref": f"res.partner,{self.showroom.id}",
                },
            }
        )

    def _shots_before(self):
        """Setările și pasul 1: lista, e-mailul și asistentul de atribuire."""
        return [
            {
                "url": f"action={self.env.ref('base_setup.action_general_configuration').id}"
                "&model=res.config.settings&view_type=form",
                "name": "01_setari.png",
                "wait": "div[name='mail_routing_keep_unrouted']",
                "timeout": 60000,
                "eval": SCROLL_TO_SETTINGS,
                "highlight": [
                    ".o_setting_box:has(div[name='mail_routing_keep_unrouted'])",
                    ".o_setting_box:has(div[name='mail_routing_keep_catchall'])",
                ],
            },
            {
                "url": self._unassigned_url(),
                "name": "02_lista_neatribuite.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": ["th[data-name='email_from']", "th[data-name='reason']"],
            },
            {
                "url": self._unassigned_url(self.mail_offer.id),
                "name": "03_email_neatribuit.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": ["button[name='action_assign']", "button[name='action_ignore']"],
            },
            {
                "url": self._unassigned_url(self.mail_offer.id),
                "name": "04_asistent_atribuire.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_assign']",
                "wait_after": ".modal .o_form_view",
                "settle": 2000,
                "eval": BLUR,
                "highlight": [
                    ".modal div[name='mode']",
                    ".modal div[name='target_ref']",
                    ".modal button[name='action_assign']",
                ],
            },
            {
                "url": self._unassigned_url(self.mail_offer.id),
                "name": "05_asistent_inregistrare_noua.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_assign']",
                "wait_after": ".modal .o_form_view",
                "eval": NEW_RECORD,
                "highlight": [".modal div[name='mode']", ".modal div[name='new_model']"],
            },
        ]

    def _assign(self):
        """Ce face operatorul în pasul 1: atribuie cererea contactului propus."""
        self.mail_offer.with_user(self.admin)._assign("res.partner", record=self.client)
        self.env.flush_all()
        return self.env["mail.message"].search([("message_id", "=", self.mail_offer.message_id)])

    def _shots_move(self, message, lang):
        """Atribuirea încheiată și pasul 2: mutarea mesajului din chatter."""
        row = ".o-mail-Message:has-text('6 rafturi')"
        return [
            {
                "url": self._partner_url(self.client),
                "name": "06_email_in_chatter.png",
                "wait": row,
                "hide_chatter": False,
                "settle": 2000,
                "highlight": [row],
            },
            {
                "url": self._partner_url(self.client),
                "name": "07_meniu_mesaj.png",
                "wait": row,
                "hide_chatter": False,
                "hover": row,
                "click_btn": f"{row} .o-mail-Message-actions button >> nth=-1",
                "wait_after": ".o-dropdown--menu",
                "highlight": {
                    "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Mută pe altă înregistrare')",
                    "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Move to Another Record')",
                },
            },
            {
                "url": self._partner_url(self.client),
                "name": "08_asistent_mutare.png",
                "wait": row,
                "hide_chatter": False,
                "eval": self._move_wizard(message, lang),
                "settle": 1500,
                "highlight": [".modal div[name='target_ref']", ".modal button[name='action_move']"],
            },
        ]

    def _move(self, message):
        wizard = self.env["mail.message.move"].with_user(self.admin)
        wizard = wizard.with_context(lang=self.admin.lang)
        wizard.create(
            {"message_ids": [Command.set(message.ids)], "target_ref": f"res.partner,{self.showroom.id}"}
        ).action_move()
        self.env.flush_all()

    def _shots_after(self):
        return [
            {
                "url": self._partner_url(self.client),
                "name": "09_nota_pe_origine.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "settle": 2000,
                "highlight": [".o-mail-Message a[data-oe-model='res.partner']"],
            },
            {
                "url": f"action={self.act_messages}&menu_id={self.menu_messages}&model=mail.message&view_type=list",
                "name": "10_lista_mesaje.png",
                "wait": ".o_list_view .o_data_row",
                "eval": """async () => {
                    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
                    for (const row of document.querySelectorAll('.o_data_row')) {
                        if (row.textContent.includes('6 rafturi')) {
                            row.querySelector('td.o_list_record_selector').click();
                        }
                    }
                    await sleep(1200);
                }""",
                "highlight": {
                    "ro_RO": ".o_control_panel button:has-text('Mută')",
                    "en_US": ".o_control_panel button:has-text('Move')",
                },
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots_before(), hide_systray=True, lang=lang)
        message = self._assign()
        self.capture_screenshots(self._shots_move(message, lang), hide_systray=True, lang=lang)
        self._move(message)
        self.capture_screenshots(self._shots_after(), hide_systray=True, lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        row = ".o-mail-Message:has-text('6 rafturi')"
        return [
            {"goto": self._unassigned_url(), "wait": ".o_list_view .o_data_row", "timeout": 60000},
            {"eval": "() => {" + SHOW_CHATTER + "}"},
            {"caption": "Emails without a destination are kept here", "hold": 1500},
            {"click": ".o_data_row:has-text('mobilier') td[name='subject']", "wait_after": ".o_form_view", "hold": 900},
            {
                "caption": "The user assigns the email to a record",
                "click": "button[name='action_assign']",
                "wait_after": ".modal .o_form_view",
                "hold": 1200,
            },
            {"caption": "The contact of the sender is proposed", "move": ".modal div[name='target_ref']", "hold": 1300},
            {"click": ".modal button[name='action_assign']", "wait_after": row},
            {"caption": "The email is now in the chatter", "move": f"{row} .o-mail-Message-body", "hold": 1500},
            {"caption": "A message can move to another record"},
            {
                "eval": "() => document.querySelector('.o-mail-Message').dispatchEvent(new MouseEvent('mouseenter'))",
                "click": f"{row} .o-mail-Message-actions button >> nth=-1",
                "wait_after": ".o-dropdown--menu",
                "hold": 800,
            },
            {
                "click": ".o-dropdown-item:has-text('Move to Another Record')",
                "wait_after": ".modal .o_form_view",
                "hold": 800,
            },
            {"click": ".modal div[name='target_ref'] input >> nth=0", "hold": 500},
            {"type": "Contact", "hold": 400},
            {
                "wait": ".o_select_menu_item:has(:text-is('Contact'))",
                "click": ".o_select_menu_item:has(:text-is('Contact'))",
                "hold": 600,
            },
            {"type": "Showroom", "into": ".modal div[name='target_ref'] input >> nth=1"},
            {
                "wait": ".o-autocomplete--dropdown-item:has-text('Showroom')",
                "click": ".o-autocomplete--dropdown-item:has-text('Showroom')",
                "hold": 800,
            },
            {"click": ".modal button[name='action_move']", "wait_after": ".o-mail-Message a[data-oe-model]"},
            {
                "caption": "A note with a link stays on the original record",
                "move": ".o-mail-Message a[data-oe-model]",
                "hold": 2000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US", intro_ms=2200, outro_ms=1800)
