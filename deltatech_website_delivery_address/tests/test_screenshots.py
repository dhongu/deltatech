# ©  2008-2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Adresa de livrare implicită în magazinul online" —
# RO pentru fișă (static/description/) și EN (static/description/en/) pentru USAGE.md.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_website_delivery_address,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

BUYER_LOGIN = "ana.ionescu@example.ro"

# fără bara de administrare a site-ului și fără bannerul de cookie-uri
HIDE_SITE_BARS = """
    document.querySelectorAll('#oe_main_menu_navbar, .o_main_navbar, .o_frontend_to_backend_nav, #website_cookies_bar')
        .forEach((e) => { e.style.display = 'none'; });
"""

# deschide lista câmpului, ca să se vadă adresele propuse
OPEN_ADDRESSES = """
    document.querySelector("div[name='delivery_address_id'] input").click();
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestWebsiteDeliveryAddressScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_website_delivery_address"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Magazin Demo SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        cls.website = env["website"].search([], limit=1)
        cls.website.company_id = company
        # paginile magazinului vin în limba site-ului, nu a utilizatorului
        ro = env["res.lang"].with_context(active_test=False).search([("code", "=", "ro_RO")])
        cls.website.sudo().write({"language_ids": [Command.link(ro.id)], "default_lang_id": ro.id})

        def address(name, street, city, state, zip_code, **values):
            return {
                "name": name,
                "street": street,
                "city": city,
                "zip": zip_code,
                "country_id": env.ref("base.ro").id,
                "state_id": env.ref(f"base.{state}").id,
                "phone": "+40 700 000 000",
                "email": "client@example.ro",
                **values,
            }

        partners = env["res.partner"].sudo()
        cls.customer = partners.create(
            address("Client Demo SRL", "Str. Sediului nr. 1", "București", "RO_B", "010101", is_company=True)
        )
        buyer = partners.create(
            address("Ana Ionescu", "Str. Sediului nr. 1", "București", "RO_B", "010101", parent_id=cls.customer.id)
        )
        # Odoo preselectează singur prima adresă de livrare (Depozit Cluj); cea implicită e alta
        partners.create(
            address(
                "Depozit Cluj",
                "Str. Fabricii nr. 7",
                "Cluj-Napoca",
                "RO_CJ",
                "400001",
                type="delivery",
                parent_id=cls.customer.id,
            )
        )
        cls.shop_address = partners.create(
            address(
                "Magazin Iași",
                "Str. Palat nr. 3",
                "Iași",
                "RO_IS",
                "700001",
                type="delivery",
                parent_id=cls.customer.id,
            )
        )
        # adresa altui client: nu trebuie să apară printre cele propuse
        other = partners.create({"name": "Alt Client SRL", "is_company": True})
        partners.create({"name": "Depozit Alt Client", "type": "delivery", "parent_id": other.id})
        cls.buyer_user = new_test_user(
            env, login=BUYER_LOGIN, groups="base.group_portal", partner_id=buyer.id, name="Ana Ionescu"
        )
        cls.buyer_user.sudo().delivery_address_id = cls.shop_address
        cls.product = env["product.template"].create(
            {
                "name": "Birou de lucru stejar",
                "type": "consu",
                "list_price": 100.0,
                "sale_ok": True,
                "is_published": True,
                "website_id": False,
                "company_id": company.id,
            }
        )
        env.flush_all()

    def _capture(self, lang):
        # Pasul 1: utilizatorul, tab-ul Preferințe, cu adresa implicită; apoi lista adreselor propuse
        user_form = {
            "path": f"/odoo/action-base.action_res_users/{self.buyer_user.id}",
            "wait": ".o_form_view .o_notebook",
            "click_tab": {"ro_RO": "Preferințe", "en_US": "Preferences"},
            "highlight": ["div[name='delivery_address_id']"],
            "settle": 2000,
        }
        self.capture_screenshots(
            [
                {**user_form, "name": "01_utilizator_adresa_implicita.png"},
                {**user_form, "name": "02_adrese_propuse.png", "eval": OPEN_ADDRESSES},
            ],
            lang=lang,
            hide_systray=True,
        )
        # Pasul 2: coșul creat de client după autentificare, apoi pagina de finalizare
        self.authenticate(BUYER_LOGIN, BUYER_LOGIN)
        self.make_jsonrpc_request(
            "/shop/cart/add",
            {
                "product_template_id": self.product.id,
                "product_id": self.product.product_variant_id.id,
                "quantity": 1,
            },
        )
        order = self.env["sale.order"].sudo().search([("partner_id", "=", self.buyer_user.partner_id.id)], limit=1)
        self.assertEqual(order.partner_shipping_id, self.shop_address)
        self.capture_screenshots(
            [
                {
                    "path": ("/en" if lang == "en_US" else "") + "/shop/checkout",
                    "name": "03_finalizare_comanda.png",
                    "wait": "#delivery_address_list, [name='address_card']",
                    "eval": HIDE_SITE_BARS,
                    "highlight": [f"[name='address_card'][data-partner-id='{self.shop_address.id}']"],
                    "settle": 2500,
                }
            ],
            login=BUYER_LOGIN,
            viewport=(1920, 900),
            lang=lang,
        )

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")
