# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Căutarea comenzilor după referința clientului în portal" — generate
# în timpul testelor, în RO (fișa) și EN (static/description/en/, pentru readme/USAGE.md), plus
# GIF-ul demo (EN, pagina de Apps).
#
# Fluxul: referința clientului pe comanda din backend, apoi portalul clientului: lista comenzilor cu
# coloana Referință, opțiunile căutării, rezultatul căutării, sortarea și lista ofertelor.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_sale_portal,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_sale_portal:TestPortalSearchScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

PORTAL_LOGIN = "client_portal"
# fără subsol; tabelul fără overflow, ca bulinele evidențierilor să nu fie tăiate de marginea lui
HIDE_FOOTER = """() => {
    document.querySelectorAll('footer, #footer').forEach((e) => e.remove());
    document.querySelectorAll('.table-responsive, .o_portal_my_doc_table, table, thead, tbody, tr, td, th, .dropdown-menu')
        .forEach((e) => { e.style.overflow = 'visible'; });
}"""
# după click pe tab, câmpul apare abia după randare: așteptăm înainte de evidențiere
WAIT_TAB = "async () => { await new Promise((r) => setTimeout(r, 1500)); }"
REFERENCE_TH = {"ro_RO": "thead th:has-text('Referință')", "en_US": "thead th:has-text('Reference')"}
# prima celulă a coloanei Referință: bulina evidențierii nu e tăiată de marginea tabelului, ca la antet
REFERENCE_TD = "table tbody tr:first-child td:nth-child(2)"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPortalSearchScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_sale_portal"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        website = env["website"].get_current_website()
        lang_ro = env.ref("base.lang_ro")
        lang_en = env.ref("base.lang_en")
        website.write(
            {
                "name": "Magazin Demo Birotică",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})

        cls.portal_user = (
            env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Atelier Tipo Print SRL",
                    "login": PORTAL_LOGIN,
                    "password": PORTAL_LOGIN,
                    "company_id": company.id,
                    "company_ids": [Command.set(company.ids)],
                    "group_ids": [Command.set(env.ref("base.group_portal").ids)],
                }
            )
        )
        partner = cls.portal_user.partner_id
        pricelist = env["product.pricelist"].create(
            {"name": "Listă standard", "currency_id": company.currency_id.id, "company_id": company.id}
        )

        def product(name, code, price):
            return env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "list_price": price,
                    "taxes_id": [Command.clear()],
                }
            )

        paper = product("Hârtie copiator A4", "HC-A4", 24.5)
        toner = product("Toner imprimantă laser", "TN-245", 310.0)
        binder = product("Biblioraft plastifiat", "BB-75", 12.0)

        def order(ref, prod, qty, confirm=True):
            sale = env["sale.order"].create(
                {
                    "partner_id": partner.id,
                    "company_id": company.id,
                    "pricelist_id": pricelist.id,
                    "client_order_ref": ref,
                    "order_line": [Command.create({"product_id": prod.id, "product_uom_qty": qty})],
                }
            )
            if confirm:
                sale.action_confirm()
            else:
                sale.action_quotation_sent()
            return sale

        cls.orders = (
            order("PO-2026-0412", paper, 20)
            | order("ATELIER-07", toner, 2)
            | order("PO-2026-0415", binder, 30)
            | order("PO-2026-0420", toner, 1)
            | order("ATELIER-09", paper, 40)
        )
        cls.quotes = order("PO-2026-0431", toner, 3, confirm=False) | order("CERERE-11", binder, 50, confirm=False)
        cls.order_ref = cls.orders[2]

    def _backend_shots(self):
        menu = self.env.ref("sale.sale_menu_root")
        action = self.env.ref("sale.action_orders")
        return [
            # 1. comanda din backend: referința clientului, în tabul Alte informații
            {
                "url": f"action={action.id}&menu_id={menu.id}&id={self.order_ref.id}&model=sale.order&view_type=form",
                "name": "01_comanda_referinta_client.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Alte informații", "en_US": "Other Info"},
                "eval": WAIT_TAB,
                "eval_wait": 500,
                "highlight": ["div[name='client_order_ref']"],
            },
        ]

    def _portal_shots(self):
        orders = {"ro_RO": "/my/orders", "en_US": "/en/my/orders"}
        search = "?search=PO-2026&search_in=client_order_ref"
        return [
            # 2. lista comenzilor: coloana Referință și caseta de căutare
            {
                "path": orders,
                "name": "02_portal_comenzi_referinta.png",
                "wait": "table",
                "eval": HIDE_FOOTER,
                "highlight": [REFERENCE_TD, "form.o_portal_search_panel"],
            },
            # 3. unde se caută: numele comenzii, referința clientului sau ambele
            {
                "path": orders,
                "name": "03_portal_optiuni_cautare.png",
                "wait": "table",
                "eval": HIDE_FOOTER,
                "click_btn": "form.o_portal_search_panel .dropdown-toggle",
                "wait_after": "form.o_portal_search_panel .dropdown-menu.show",
                "highlight": ["form.o_portal_search_panel .dropdown-menu"],
            },
            # 4. rezultatul: doar comenzile cu „PO-2026" în referință, textul rămâne în casetă
            {
                "path": {lang: path + search for lang, path in orders.items()},
                "name": "04_portal_rezultat_cautare.png",
                "wait": "table",
                "eval": HIDE_FOOTER,
                "highlight": ["form.o_portal_search_panel"],
            },
            # 5. sortarea după numele comenzii sau referința clientului
            {
                "path": orders,
                "name": "05_portal_sortare.png",
                "wait": "table",
                "eval": HIDE_FOOTER,
                "click_btn": "#portal_searchbar_sortby",
                "wait_after": ".dropdown-menu.show",
                "highlight": [".dropdown-menu.show"],
            },
            # 6. lista ofertelor: aceeași coloană și aceeași căutare
            {
                "path": {"ro_RO": "/my/quotes", "en_US": "/en/my/quotes"},
                "name": "06_portal_oferte_referinta.png",
                "wait": "table",
                "eval": HIDE_FOOTER,
                "highlight": [REFERENCE_TD, "form.o_portal_search_panel"],
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._backend_shots(), hide_systray=True, lang=lang)
        self.capture_screenshots(self._portal_shots(), login=PORTAL_LOGIN, viewport=(1600, 900), lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    def _gif_steps(self):
        return [
            {"path": "/en/my/orders", "wait": "table"},
            {"caption": "Customers see their own reference on each order"},
            {"move": REFERENCE_TH["en_US"], "hold": 1500},
            {"caption": "A few characters of the reference are enough"},
            {"type": "0415", "into": "form.o_portal_search_panel input[name='search']"},
            {"press": "Enter", "wait_after": "table", "hold": 800},
            {"caption": "The matching order is found at once"},
            {"move": "table tbody tr", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), login=PORTAL_LOGIN, lang="en_US")
