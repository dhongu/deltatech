# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Urmărirea prețurilor concurenței pe produs", pe compania
# „Demo Tehnică de Birou SRL" în RON: în RO pentru fișă și în EN (static/description/en/)
# pentru readme/USAGE.md.
#
# Seedează un produs cu cinci linii de concurenți. Patru sunt preluate cu metoda reală a
# modulului (_do_fetch), pe pagini HTML sintetice servite fără rețea: preț în RON, preț în
# EUR declarat în metadatele paginii (linia trece din RON în EUR), monedă necunoscută
# (preluare respinsă) și pagină fără preț. A cincea linie e nou adăugată, încă nepreluată.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_competitors_price,deltatech_doc_screenshots \
#       --test-tags=/deltatech_competitors_price:TestCompetitorsPriceScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest
from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


class _Page:
    """Răspuns HTTP minimal pentru _do_fetch (pagina concurentului, fără rețea)."""

    def __init__(self, html):
        self.text = html
        self.content = html.encode("utf-8")

    def raise_for_status(self):
        return None


def _og_page(amount=None, currency=None):
    meta = ""
    if amount:
        meta += f'<meta property="product:price:amount" content="{amount}">'
    if currency:
        meta += f'<meta property="product:price:currency" content="{currency}">'
    return f"<html><head>{meta}</head><body><h1>Imprimantă laser</h1></body></html>"


# Afișează coloanele opționale cerute (ascunse implicit) în tabelul liniilor de concurenți:
# deschide meniul coloanelor opționale, bifează câmpurile și închide meniul.
SHOW_OPTIONAL_COLUMNS = """async (names) => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const toggle = () => document
        .querySelector("div[name='competitor_price_ids'] .o_optional_columns_dropdown_toggle")
        .closest('button, .dropdown-toggle, .o-dropdown');
    toggle().click();
    await sleep(600);
    for (const name of names) {
        const box = document.querySelector(`.o-dropdown--menu input[name='${name}']`);
        if (box && !box.checked) {
            box.click();
            await sleep(600);
        }
    }
    if (document.querySelector('.o-dropdown--menu')) {
        toggle().click();
        await sleep(600);
    }
}"""


def _show_columns(*names, then=""):
    """Expresie JS: afișează coloanele opționale, apoi rulează ``then`` (după re-randare)."""
    return f"(async () => {{ await ({SHOW_OPTIONAL_COLUMNS})({list(names)!r}); {then} }})()"


TAB = "div[name='competitor_price_ids']"
# antetul coloanei „Preluare automată" e trunchiat la lățimea unei coloane bifă: îl lăsăm
# pe două rânduri (Odoo își impune lățimile coloanelor, deci nu o lățim)
WIDEN_AUTO_FETCH = (
    "const st = document.createElement('style');"
    "st.textContent = \"div[name='competitor_price_ids'] th[data-name='auto_fetch'],"
    " div[name='competitor_price_ids'] th[data-name='auto_fetch'] *"
    ' {white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}";'
    "document.head.appendChild(st);"
)
COMPETITOR_TAB = {"ro_RO": "Prețuri concurenți", "en_US": "Competitor Prices"}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestCompetitorsPriceScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_competitors_price"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Tehnică de Birou SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        ron = company.currency_id
        # EUR activă, ca prețul preluat în EUR să apară cu simbolul monedei
        env.ref("base.EUR").active = True

        cls.product = env["product.template"].create(
            {
                "name": "Imprimantă laser monocrom A4",
                "default_code": "IMP-LM-310",
                "list_price": 1199.0,
            }
        )
        Line = env["deltatech.competitor.price"]

        def line(name, url, auto=False):
            return Line.create(
                {
                    "product_tmpl_id": cls.product.id,
                    "competitor_name": name,
                    "product_url": url,
                    "currency_id": ron.id,
                    "auto_fetch": auto,
                }
            )

        cls.fetched = [
            (
                line("Magazin Alfa", "https://www.magazin-alfa.example/imprimanta-lm-310", True),
                _og_page("1149.99", "RON"),
            ),
            (line("Magazin Beta", "https://shop.magazin-beta.example/p/lm-310", True), _og_page("229.90", "EUR")),
            (line("Magazin Delta", "https://www.magazin-delta.example/lm310"), _og_page()),
            (line("Magazin Gama", "https://www.magazin-gama.example/item/lm-310"), _og_page("1189.00", "XYZ")),
        ]
        line("Magazin Omega", "https://www.magazin-omega.example/lm-310")

    def _fetch(self, lang):
        """Preia prețurile cu metoda reală a modulului, în limba capturii.

        Starea preluării se salvează ca text în limba utilizatorului de la momentul preluării,
        deci preluarea rulează separat pentru fiecare limbă a capturilor.
        """
        model = type(self.env["deltatech.competitor.price"])
        for rec, html in self.fetched:
            with patch.object(model, "_get_public_url", lambda self, url, headers, _html=html: _Page(_html)):
                rec.with_context(lang=lang)._do_fetch()
        self.env.flush_all()

    def _product_url(self):
        action = self.env.ref("product.product_template_action")
        return f"action={action.id}&model=product.template&view_type=form&id={self.product.id}"

    def _shots(self):
        rows = f"{TAB} tbody tr.o_data_row"
        return [
            {
                "url": self._product_url(),
                "name": "01_produs_tab_preturi_concurenti.png",
                "wait": ".o_form_view",
                "click_tab": COMPETITOR_TAB,
                "highlight": [
                    ".o_notebook .nav-link.active",
                    f"{TAB} th[data-name='competitor_name']",
                    f"{TAB} th[data-name='product_url']",
                ],
            },
            {
                "url": self._product_url(),
                "name": "02_preluare_pret.png",
                "wait": ".o_form_view",
                "click_tab": COMPETITOR_TAB,
                "eval": _show_columns("currency_id"),
                "eval_wait": 1200,
                "highlight": [
                    f"{rows}:nth-child(2) button[name='action_fetch_price']",
                    f"{TAB} th[data-name='currency_id']",
                    f"{TAB} th[data-name='fetch_status']",
                ],
            },
            {
                "url": self._product_url(),
                "name": "03_comparare_pret_propriu.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='list_price']"],
            },
            {
                "url": self._product_url(),
                "name": "04_preluare_automata.png",
                "wait": ".o_form_view",
                "click_tab": COMPETITOR_TAB,
                "eval": _show_columns("currency_id", "auto_fetch", then=WIDEN_AUTO_FETCH),
                "eval_wait": 1200,
                "highlight": [f"{TAB} th[data-name='auto_fetch']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._fetch("ro_RO")
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._fetch("en_US")
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
