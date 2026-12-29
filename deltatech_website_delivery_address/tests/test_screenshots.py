# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Adresa de livrare implicită a clientului", în RO (fișa) și
# EN (readme/USAGE.md), pe compania „Demo Magazin SRL".
#
# Seed:
#   - firma client „Construct Demo SRL", cu adresele de livrare „Depozit Cluj" și „Șantier Iași" și
#     cu utilizatorul de portal „Andrei Ionescu";
#   - altă firmă client, „Alfa Distribuție SRL", cu adresa „Depozit Alfa", care nu trebuie propusă.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_delivery_address,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_delivery_address:TestDeliveryAddressScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

VIEWPORT = (1920, 1080)
CUSTOMER_LOGIN = "andrei.ionescu"
FIELD = ".o_field_widget[name='delivery_address_id']"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestDeliveryAddressScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_delivery_address"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        env.ref("base.user_admin").write({"company_ids": [Command.link(company.id)], "company_id": company.id})

        # site-ul în română (fără prefix în adresă) și în engleză (/en/...)
        website = env["website"].search([("company_id", "=", company.id)], limit=1)
        langs = env["res.lang"].with_context(active_test=False).search([("code", "in", ("ro_RO", "en_US"))])
        langs.active = True
        ro = langs.filtered(lambda lang: lang.code == "ro_RO")
        website.write({"language_ids": [Command.set(langs.ids)], "default_lang_id": ro.id})

        romania = {"country_id": env.ref("base.ro").id, "phone": "+40 21 555 0100"}
        cluj = {**romania, "city": "Cluj-Napoca", "zip": "400001", "state_id": env.ref("base.RO_CJ").id}
        iasi = {**romania, "city": "Iași", "zip": "700001", "state_id": env.ref("base.RO_IS").id}
        customer, other = env["res.partner"].create(
            [
                {**cluj, "name": "Construct Demo SRL", "is_company": True, "street": "Str. Fabricii nr. 5"},
                {**iasi, "name": "Alfa Distribuție SRL", "is_company": True, "street": "Str. Gării nr. 2"},
            ]
        )
        buyer, _depot, site, _other_depot = env["res.partner"].create(
            [
                {
                    **cluj,
                    "name": "Andrei Ionescu",
                    "email": "andrei.ionescu@example.com",
                    "street": "Str. Fabricii nr. 5",
                    "parent_id": customer.id,
                },
                {
                    **cluj,
                    "name": "Depozit Cluj",
                    "email": "depozit@example.com",
                    "type": "delivery",
                    "street": "Str. Depozitelor nr. 8",
                    "parent_id": customer.id,
                },
                {
                    **iasi,
                    "name": "Șantier Iași",
                    "email": "santier@example.com",
                    "type": "delivery",
                    "street": "Bd. Independenței nr. 7",
                    "parent_id": customer.id,
                },
                {**iasi, "name": "Depozit Alfa", "type": "delivery", "street": "Str. Gării 4", "parent_id": other.id},
            ]
        )
        cls.portal_user = (
            env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "partner_id": buyer.id,
                    "login": CUSTOMER_LOGIN,
                    "password": CUSTOMER_LOGIN,
                    "company_id": company.id,
                    "company_ids": [Command.set(company.ids)],
                    "group_ids": [Command.set([env.ref("base.group_portal").id])],
                    "delivery_address_id": site.id,
                }
            )
        )
        cls.site_address = site
        env.ref("base.RON").active = True
        env["product.pricelist"].search([]).write({"currency_id": env.ref("base.RON").id})
        cls.product = env["product.product"].create(
            {"name": "Imprimantă laser A4", "list_price": 899.0, "is_published": True, "taxes_id": [Command.clear()]}
        )
        env.flush_all()

    def _admin_shots(self):
        form = (
            f"action={self.env.ref('base.action_res_users').id}&model=res.users&id={self.portal_user.id}&view_type=form"
        )
        preferences = {"ro_RO": "Preferințe", "en_US": "Preferences"}
        return [
            # Pasul 1 — câmpul din fila Preferințe, cu lista deschisă: doar adresele firmei clientului
            {
                "url": form,
                "name": "01_adresa_implicita.png",
                "wait": ".o_form_view .o_notebook",
                "timeout": 60000,
                "click_tab": preferences,
                "eval": f'document.querySelector("{FIELD} input").click()',
                "eval_wait": 2000,
                "highlight": [f".o_cell:has(> {FIELD}), {FIELD}"],
                "settle": 1500,
            },
        ]

    def _customer_shots(self):
        return [
            # Pasul 2 — pasul Adresa al comenzii, cu adresa implicită deja aleasă
            {
                "path": {"ro_RO": "/shop/checkout", "en_US": "/en/shop/checkout"},
                "name": "02_adresa_preselectata.png",
                "wait": "#delivery_address_list",
                "highlight": ["#delivery_address_list .card.border-primary"],
                "settle": 2500,
            },
        ]

    def _add_to_cart(self):
        """Coșul se creează de pe site, ca la client: atunci se preia adresa implicită."""
        self.authenticate(CUSTOMER_LOGIN, CUSTOMER_LOGIN)
        self.make_jsonrpc_request(
            "/shop/cart/add",
            {"product_template_id": self.product.product_tmpl_id.id, "product_id": self.product.id, "quantity": 1},
        )
        order = self.env["sale.order"].search([("partner_id", "=", self.portal_user.partner_id.id)], limit=1)
        self.assertEqual(order.partner_shipping_id, self.site_address)

    def test_capture_fise(self):
        self.capture_screenshots(self._admin_shots(), viewport=VIEWPORT)
        self._add_to_cart()
        self.capture_screenshots(self._customer_shots(), login=CUSTOMER_LOGIN, viewport=VIEWPORT)

    def test_capture_usage(self):
        self.capture_screenshots(self._admin_shots(), viewport=VIEWPORT, lang="en_US")
        self._add_to_cart()
        self.capture_screenshots(self._customer_shots(), login=CUSTOMER_LOGIN, viewport=VIEWPORT, lang="en_US")
