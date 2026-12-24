# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Localitatea aleasă din listă pe site și în portal", în limba RO.
#
# Rulare:
#   <python> /opt/odoo20/odoo/odoo-bin -c /etc/odoo20.conf -d <db> -i deltatech_website_city,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_city:TestWebsiteCityScreenshots --stop-after-init
import json
import unittest
from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

ADDRESS_URL = "/shop/address?address_type=delivery&callback=/shop/checkout"
FORM = "form[name='address_form']"

CONTACT = {
    "name": "Ion Popescu",
    "email": "ion.popescu@example.ro",
    "phone": "+40 722 123 456",
    "street": "Str. Florilor nr. 5",
}


def address_js(steps, open_list=False, submit=False):
    """Completează contactul, apoi alege pe rând opțiunile ``steps`` = [(select, id), ...].

    ``open_list`` desfășoară lista localităților pe pagină: lista nativă a browserului nu apare în capturi.
    """
    return f"""(async () => {{
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    // butonul „Editor” al administratorului acoperă logoul site-ului
    const style = document.createElement("style");
    style.textContent = ".o_frontend_to_backend_nav {{display: none !important}}";
    document.head.appendChild(style);
    const form = document.querySelector("{FORM}");
    await sleep(1000);
    for (const [name, value] of Object.entries({json.dumps(CONTACT)})) {{
        const input = form.querySelector(`[name='${{name}}']`);
        if (input) {{
            input.value = value;
        }}
    }}
    for (const [name, value] of {json.dumps(steps)}) {{
        const select = form.querySelector(`select[name='${{name}}']`);
        select.value = value;
        select.dispatchEvent(new Event("change", {{bubbles: true}}));
        await sleep(1500);
    }}
    if ({json.dumps(open_list)}) {{
        const cities = form.querySelector("select[name='city_id']");
        cities.size = cities.options.length;
        cities.style.height = "auto";
    }}
    if ({json.dumps(submit)}) {{
        const buttons = [...document.getElementsByName("website_sale_main_button")];
        (buttons.find((button) => button.offsetParent) || buttons[0]).click();
    }}
}})()"""


HIDE_EDITOR_JS = """(() => {
    const style = document.createElement("style");
    style.textContent = ".o_frontend_to_backend_nav {display: none !important}";
    document.head.appendChild(style);
})()"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestWebsiteCityScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_city"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Magazin Demo SRL")
        env = cls.env
        lang_ro = env.ref("base.lang_ro")
        cls.website = env["website"].search([], limit=1)
        cls.website.write(
            {
                "name": "Magazin Demo Grădina",
                "language_ids": [Command.set(lang_ro.ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        cls.country = env.ref("base.ro")
        cls.country.write({"enforce_cities": True, "state_required": True})
        cls.other_country = env.ref("base.de")
        State = env["res.country.state"]
        cls.state = State.search([("country_id", "=", cls.country.id), ("code", "=", "CJ")], limit=1)
        bucharest = State.search([("country_id", "=", cls.country.id), ("code", "=", "B")], limit=1)
        City = env["res.city"]
        cls.cities = City.create(
            [
                {"name": name, "zipcode": code, "state_id": cls.state.id, "country_id": cls.country.id}
                for name, code in (
                    ("Cluj-Napoca", "400001"),
                    ("Dej", "405200"),
                    ("Florești", "407280"),
                    ("Gherla", "405300"),
                    ("Turda", "401001"),
                )
            ]
        )
        capital = City.create(
            {"name": "București", "zipcode": "030167", "state_id": bucharest.id, "country_id": cls.country.id}
        )
        # adresa de facturare completă, ca finalizarea comenzii să nu o ceară pe ea întâi
        customer = env.ref("base.user_admin").partner_id
        customer.write(
            {
                "street": "Bd. Unirii nr. 1",
                "city": "București",
                "city_id": capital.id,
                "zip": "030167",
                "country_id": cls.country.id,
                "state_id": bucharest.id,
                "email": "admin@example.ro",
                "phone": "+40 21 123 4567",
            }
        )
        Product = env["product.product"]
        product = Product.create(
            {
                "name": "Ghiveci ceramic 30 cm",
                "type": "consu",
                "list_price": 89.0,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
            }
        )
        cls.carrier = env["delivery.carrier"].create(
            {
                "name": "Curier Demo",
                "delivery_type": "fixed",
                "fixed_price": 20.0,
                "is_published": True,
                "product_id": Product.create({"name": "Livrare prin curier", "type": "service"}).id,
            }
        )
        cls.order = env["sale.order"].create(
            {
                "partner_id": customer.id,
                "website_id": cls.website.id,
                "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 1})],
            }
        )

    def _shot(self, name, steps, highlight, **options):
        extra = {key: options.pop(key) for key in ("eval_wait", "settle") if key in options}
        return {
            "path": ADDRESS_URL,
            "name": name,
            "wait": FORM,
            "eval": address_js(steps, **options),
            "eval_wait": 1000,
            "highlight": highlight,
            **extra,
        }

    def test_capture_fise(self):
        country = ("country_id", str(self.country.id))
        state = ("state_id", str(self.state.id))
        city = ("city_id", str(self.cities[2].id))
        options = {"viewport": (1400, 1100), "hide_systray": True}
        self.capture_screenshots(
            [
                self._shot("01_adresa_site.png", [country], ["#div_country", "#div_state"]),
                self._shot("02_judet_localitati.png", [country, state], ["#div_state", "#div_city_id"], open_list=True),
                self._shot("03_cod_postal.png", [country, state, city], ["#div_city_id", "#div_zip"]),
                self._shot(
                    "04_schimbare_tara.png",
                    [country, state, city, ("country_id", str(self.other_country.id))],
                    ["#div_country", "#div_city", "#div_zip"],
                ),
            ],
            **options,
        )
        # curierul ales are catalog propriu: modulele de curierat îl dau prin _get_city_domain()
        self.order.carrier_id = self.carrier
        self.env.flush_all()
        served = self.cities[0] | self.cities[4]
        with patch.object(
            type(self.env["delivery.carrier"]),
            "_get_city_domain",
            lambda carrier: [("id", "in", served.ids)],
            create=True,
        ):
            self.capture_screenshots(
                [self._shot("05_localitati_curier.png", [country, state], ["#div_city_id"], open_list=True)],
                **options,
            )
        self.capture_screenshots(
            [
                self._shot(
                    "06_adresa_salvata.png",
                    [country, state, city],
                    ["div[name='address_card']:has-text('Ion Popescu')"],
                    submit=True,
                    eval_wait=5000,
                    settle=2500,
                ),
                # aceeași captură, refăcută pe pagina încărcată după salvare: scriptul care ascunde
                # butonul „Editor” se pierde la navigare
                {
                    "path": "/shop/checkout",
                    "name": "06_adresa_salvata.png",
                    "wait": "div[name='address_card']",
                    "eval": HIDE_EDITOR_JS,
                    "highlight": ["div[name='address_card']:has-text('Ion Popescu')"],
                    "settle": 2500,
                },
            ],
            **options,
        )
