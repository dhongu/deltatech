# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Validarea telefonului în magazinul online" — generate în timpul
# testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo pentru Apps (EN).
#
# Fluxul: formularul de adresă din checkout cu un număr local, eroarea la un număr invalid,
# salvarea adresei și numărul rescris în format internațional.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_website_phone_validation,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_phone_validation:TestPhoneValidationScreenshots --stop-after-init
import json
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

ADDRESS_URL = "/shop/address?address_type=delivery&callback=/shop/checkout"

ADDRESS = {
    "name": "Ion Popescu",
    "email": "ion.popescu@example.ro",
    "street": "Str. Florilor nr. 5",
    "city": "Cluj-Napoca",
    "zip": "400001",
}


def fill_address_js(phone, submit=False):
    """Completează formularul de adresă cu numărul dat; opțional îl trimite cu butonul principal.

    La trimitere, așteaptă fie mesajul de eroare (număr invalid), fie plecarea de pe pagină.
    """
    values = dict(ADDRESS, phone=phone)
    return f"""async () => {{
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const form = document.querySelector("form[name='address_form']");
    const values = {json.dumps(values)};
    for (const [name, value] of Object.entries(values)) {{
        const input = form.querySelector(`[name='${{name}}']`);
        if (input) {{
            input.value = value;
            input.dispatchEvent(new Event("input", {{bubbles: true}}));
            input.dispatchEvent(new Event("change", {{bubbles: true}}));
        }}
    }}
    await sleep(600);
    const state = form.querySelector("select[name='state_id']");
    if (state) {{
        const option = [...state.options].find((o) => o.textContent.includes("Cluj"));
        if (option) {{
            state.value = option.value;
            state.dispatchEvent(new Event("change", {{bubbles: true}}));
        }}
    }}
    if ({json.dumps(submit)}) {{
        const buttons = [...document.getElementsByName("website_sale_main_button")];
        (buttons.find((button) => button.offsetParent) || buttons[0]).click();
        for (let i = 0; i < 50 && !document.querySelector("#errors h5"); i++) {{
            await sleep(200);
        }}
    }}
}}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPhoneValidationScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_phone_validation"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        # în 20.0 get_current_website() nu mai există; site-ul implicit e în base
        cls.website = cls.env.ref("base.default_website")
        lang_ro = cls.env.ref("base.lang_ro")
        lang_en = cls.env.ref("base.lang_en")
        # magazinul în română, cu engleza ca a doua limbă (capturile EN pentru USAGE.md)
        cls.website.write(
            {
                "name": "Magazin Demo Grădina",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        country_ro = cls.env.ref("base.ro")
        state_b = cls.env["res.country.state"].search([("country_id", "=", country_ro.id), ("code", "=", "B")], limit=1)
        # adresa de facturare a clientului (adminul) completă, ca checkout-ul să nu ceară întâi facturarea
        admin_partner = cls.env.ref("base.user_admin").partner_id
        admin_partner.write(
            {
                "street": "Bd. Unirii nr. 1",
                "city": "București",
                "zip": "030167",
                "country_id": country_ro.id,
                "state_id": state_b.id,
                "email": "admin@example.ro",
                "phone": "+40 21 123 4567",
            }
        )
        product = cls.env["product.product"].create(
            {
                "name": "Ghiveci ceramic 30 cm",
                "type": "consu",
                "list_price": 89.0,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
            }
        )
        product.product_tmpl_id.update_field_translations(
            "name", {"ro_RO": "Ghiveci ceramic 30 cm", "en_US": "Ceramic pot 30 cm"}
        )
        # coșul deschis al clientului: magazinul îl regăsește la autentificare
        cls.env["sale.order"].create(
            {
                "partner_id": admin_partner.id,
                "website_id": cls.website.id,
                "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 1})],
            }
        )

    def _shots(self):
        card = "div[name='address_card']:has-text('Ion Popescu')"
        return [
            # 1. formularul de adresă din checkout, cu numărul în formatul local
            {
                "path": {"ro_RO": ADDRESS_URL, "en_US": f"/en{ADDRESS_URL}"},
                "name": "01_adresa_numar_local.png",
                "wait": "form[name='address_form']",
                "eval": fill_address_js("0722 123 456"),
                "eval_wait": 1000,
                "highlight": ["#div_phone", "a[name='website_sale_main_button']:visible"],
            },
            # 2. un număr care nu există în România: adresa nu se salvează, apare mesajul de eroare
            {
                "path": {"ro_RO": ADDRESS_URL, "en_US": f"/en{ADDRESS_URL}"},
                "name": "02_numar_invalid.png",
                "wait": "form[name='address_form']",
                "eval": fill_address_js("0722 12", submit=True),
                "eval_wait": 1000,
                "highlight": ["#errors h5", "#div_phone"],
            },
            # 3. numărul local valid: adresa se salvează și apare în checkout
            {
                "path": {"ro_RO": ADDRESS_URL, "en_US": f"/en{ADDRESS_URL}"},
                "name": "03_adresa_salvata.png",
                "wait": "form[name='address_form']",
                "eval": fill_address_js("0722 123 456", submit=True),
                "eval_wait": 4000,
                "settle": 3000,
                "highlight": ["#delivery_address_list"],
            },
            # 4. adresa redeschisă: telefonul rescris în format internațional
            {
                "path": {"ro_RO": "/shop/checkout", "en_US": "/en/shop/checkout"},
                "name": "04_numar_format_international.png",
                "wait": card,
                "click_btn": f"{card} a.js_edit_address",
                "wait_after": "form[name='address_form']",
                "highlight": ["#div_phone"],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1100), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1100), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        card = "div[name='address_card']:has-text('Ion Popescu')"
        main_button = "a[name='website_sale_main_button']:visible"
        phone = "input[name='phone']"
        return [
            {"path": f"/en{ADDRESS_URL}", "wait": "form[name='address_form']", "eval": fill_address_js("")},
            {"caption": "At checkout, the customer types the phone number", "move": phone},
            {"type": "0722 12", "into": phone},
            {"caption": "A number that cannot exist is refused", "click": main_button, "wait_after": "#errors h5"},
            {"hold": 2500},
            {"caption": "A valid local number goes through", "type": "0722 123 456", "into": phone, "clear": True},
            {"click": main_button, "wait_after": card, "hold": 1500},
            {"caption": "Saved in international format, with the country prefix"},
            {"click": f"{card} a.js_edit_address", "wait_after": "form[name='address_form']"},
            {"move": phone, "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
