# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Țara preselectată la adresa din comanda online", în RO (fișa) și
# EN (readme/USAGE.md), pe compania „Demo Magazin SRL" din România.
#
# Seed: clienta „Ioana Marin", utilizator de portal fără țară pe fișa ei, cu un coș deschis pe site.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_country,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_country:TestWebsiteCountryScreenshots --stop-after-init
import json
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

VIEWPORT = (1920, 1080)
CUSTOMER_LOGIN = "ioana.marin"
COUNTRY_FIELD = "div:has(> #o_country_id)"
STATE_FIELD = "div:has(> select[name='state_id'])"

# completează adresa ca un client, fără să atingă țara
FILL_JS = """(async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    // interacțiunea formularului pornește după ce încarcă datele țării
    await sleep(2000);
    // avertismentul standard „editați adresele de livrare și facturare" nu ține de pas
    document.querySelectorAll('.o_customer_address_fill > div > .alert-warning').forEach((el) => el.remove());
    const form = document.querySelector('form.address_autoformat');
    for (const [name, value] of Object.entries(%s)) {
        form[name].value = value;
        form[name].dispatchEvent(new Event('change', {bubbles: true}));
    }
})()"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestWebsiteCountryScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_country"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        env.ref("base.user_admin").write({"company_ids": [Command.link(cls.company.id)], "company_id": cls.company.id})

        # site-ul în română (fără prefix în adresă) și în engleză (/en/...)
        website = env["website"].search([("company_id", "=", cls.company.id)], limit=1)
        langs = env["res.lang"].with_context(active_test=False).search([("code", "in", ("ro_RO", "en_US"))])
        langs.active = True
        ro = langs.filtered(lambda lang: lang.code == "ro_RO")
        website.write({"language_ids": [Command.set(langs.ids)], "default_lang_id": ro.id})

        portal_user = (
            env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Ioana Marin",
                    "login": CUSTOMER_LOGIN,
                    "password": CUSTOMER_LOGIN,
                    "email": "ioana.marin@example.com",
                    "company_id": cls.company.id,
                    "company_ids": [Command.set(cls.company.ids)],
                    "group_ids": [Command.set([env.ref("base.group_portal").id])],
                }
            )
        )
        cls.customer = portal_user.partner_id
        cls.customer.write({"phone": "+40 722 000 111", "country_id": False})

        env.ref("base.RON").active = True
        env["product.pricelist"].search([]).write({"currency_id": env.ref("base.RON").id})
        product = env["product.product"].create(
            {"name": "Imprimantă laser A4", "list_price": 899.0, "is_published": True, "taxes_id": [Command.clear()]}
        )
        order = env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "website_id": website.id,
                "company_id": cls.company.id,
                "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 1, "price_unit": 899.0})],
            }
        )
        assert order.partner_id == cls.customer
        cls.state_cluj = env.ref("base.RO_CJ")
        env.flush_all()

    def _admin_shots(self):
        return [
            # Pasul 1 — țara companiei site-ului
            {
                "url": f"model=res.company&id={self.company.id}&view_type=form",
                "name": "01_tara_companiei.png",
                "wait": ".o_form_view .o_field_widget[name='country_id']",
                "timeout": 60000,
                "highlight": [".o_field_widget[name='country_id']"],
                "settle": 2500,
            },
        ]

    def _customer_shots(self):
        address = f"/shop/address?partner_id={self.customer.id}&address_type=billing"
        return [
            # Pasul 2 — formularul de adresă, așa cum se deschide
            {
                "path": {"ro_RO": address, "en_US": f"/en{address}"},
                "name": "02_tara_preselectata.png",
                "wait": "form.address_autoformat",
                "eval": FILL_JS % "{}",
                "highlight": [COUNTRY_FIELD, STATE_FIELD],
                "settle": 1500,
            },
            # Pasul 3 — județul ales direct, fără a realege țara
            {
                "path": {"ro_RO": address, "en_US": f"/en{address}"},
                "name": "03_judet_ales.png",
                "wait": "form.address_autoformat",
                "eval": FILL_JS
                % json.dumps(
                    {
                        "street": "Str. Lalelelor nr. 12",
                        "zip": "400001",
                        "city": "Cluj-Napoca",
                        "state_id": str(self.state_cluj.id),
                    }
                ),
                "highlight": [STATE_FIELD],
                "settle": 1500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._admin_shots(), viewport=VIEWPORT)
        self.capture_screenshots(self._customer_shots(), login=CUSTOMER_LOGIN, viewport=VIEWPORT)

    def test_capture_usage(self):
        self.capture_screenshots(self._admin_shots(), viewport=VIEWPORT, lang="en_US")
        self.capture_screenshots(self._customer_shots(), login=CUSTOMER_LOGIN, viewport=VIEWPORT, lang="en_US")
