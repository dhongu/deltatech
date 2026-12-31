# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Protecția paginării din magazinul online" — generate în timpul
# testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo pentru Apps (EN).
#
# Fluxul: ultima pagină reală a unei categorii din magazin (servită normal), pagina de după ea
# (refuzată cu 404) și o sortare invalidă în `?order=` (refuzată cu 404, nu cu eroare 500).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_website_pager_guard,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_pager_guard:TestPagerGuardScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

PRODUCTS = [
    ("Foarfecă de grădină", "Pruning shears"),
    ("Greblă metalică", "Metal rake"),
    ("Hârleț", "Spade"),
    ("Furcă de grădină", "Garden fork"),
    ("Sapă", "Hoe"),
    ("Stropitoare 10 l", "Watering can 10 l"),
    ("Mănuși de grădină", "Garden gloves"),
    ("Furtun 25 m", "Garden hose 25 m"),
    ("Roabă", "Wheelbarrow"),
]


def address_bar_js(path, status):
    """Bară de adresă desenată deasupra paginii: captura arată adresa cerută și codul de răspuns.

    Elimină și subsolul site-ului, care nu ține de flux.
    """
    color = "#198754" if status == 200 else "#dc3545"
    label = {200: "200 OK", 404: "404 Not Found"}[status]
    return f"""() => {{
    document.querySelectorAll("footer, #footer, .o_footer_copyright, .o_main_navbar").forEach((e) => e.remove());
    const bar = document.createElement("div");
    bar.id = "tb_address_bar";
    bar.style.cssText = "display:flex;gap:12px;align-items:center;margin:12px auto;max-width:860px;"
        + "padding:8px 16px;border:1px solid #ced4da;border-radius:20px;background:#f1f3f4;"
        + "font:15px monospace;color:#212529";
    bar.innerHTML = `<span style="flex:1">https://magazin.example.ro{path}</span>`
        + `<span style="color:#fff;background:{color};border-radius:10px;padding:2px 10px">{label}</span>`;
    document.body.prepend(bar);
}}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPagerGuardScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_pager_guard"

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
        # magazinul în română, cu engleza ca a doua limbă (capturile EN pentru USAGE.md);
        # 4 produse pe pagină: cele 9 produse ale categoriei încap pe 3 pagini
        cls.website.write(
            {
                "name": "Magazin Demo Grădina",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
                "shop_ppg": 4,
            }
        )
        cls.category = cls.env["product.public.category"].create({"name": "Unelte de grădină"})
        cls.category.update_field_translations("name", {"ro_RO": "Unelte de grădină", "en_US": "Garden tools"})
        for index, (name_ro, name_en) in enumerate(PRODUCTS):
            template = cls.env["product.template"].create(
                {
                    "name": name_ro,
                    "type": "consu",
                    "list_price": 20.0 + 5 * index,
                    "sale_ok": True,
                    "is_published": True,
                    "website_id": cls.website.id,
                    "website_sequence": 10 * (index + 1),
                    "public_categ_ids": [Command.set(cls.category.ids)],
                }
            )
            template.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        # adresa categoriei în fiecare limbă (slug-ul urmează numele tradus)
        cls.category_paths = {
            lang: f"/shop/category/{cls.env['ir.http'].with_context(lang=lang)._slug(cls.category.with_context(lang=lang))}"
            for lang in ("ro_RO", "en_US")
        }

    def _paths(self, path):
        """Adresa în fiecare limbă; `{category}` se înlocuiește cu adresa categoriei în acea limbă."""
        return {
            "ro_RO": path.format(category=self.category_paths["ro_RO"]),
            "en_US": "/en" + path.format(category=self.category_paths["en_US"]),
        }

    def _not_found_html(self, path, lang):
        """Pagina 404 servită vizitatorului la `path`, cu adresa serverului ca bază.

        Capturile nu pot deschide direct o adresă cu răspuns 404 (le tratează ca eșec), deci
        pagina se cere aici, se verifică codul ei și se pozează ca HTML.
        """
        self.opener.cookies.set("frontend_lang", lang)
        response = self.url_open(path)
        self.assertEqual(response.status_code, 404, path)
        return response.text.replace("<head>", f'<head><base href="{self.base_url()}/">', 1)

    def _shot_404(self, name, path):
        return {
            "html": {lang: self._not_found_html(url, lang) for lang, url in self._paths(path).items()},
            "name": name,
            "settle": 2500,
            "eval": {lang: address_bar_js(url, 404) for lang, url in self._paths(path).items()},
            "highlight": ["#tb_address_bar", "#wrap h2"],
        }

    def _shots(self):
        last_page = "{category}/page/3"
        return [
            # 1. ultima pagină reală a categoriei: servită normal, cu paginarea 1-2-3
            {
                "path": self._paths(last_page),
                "name": "01_ultima_pagina_reala.png",
                "wait": "#products_grid",
                "settle": 2500,
                "eval": {lang: address_bar_js(url, 200) for lang, url in self._paths(last_page).items()},
                "highlight": ["#tb_address_bar", "#o_wsale_pager .pagination"],
            },
            # 2. pagina de după ultima: 404 în loc de conținutul paginii 3
            self._shot_404("02_pagina_inexistenta_404.png", "{category}/page/4"),
            # 3. o sortare pe care baza de date nu o poate face: 404, nu eroare 500
            self._shot_404("03_sortare_invalida_404.png", "/shop?order=1034054500"),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1100), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1100), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        first = f"/en{self.category_paths['en_US']}"
        last = f"{first}/page/3"
        beyond = f"{first}/page/4"
        return [
            {"path": first, "wait": "#products_grid", "eval": address_bar_js(first, 200)},
            {"caption": "The category fits on three shop pages", "move": "#o_wsale_pager .pagination", "hold": 1200},
            {
                "click": "#o_wsale_pager .pagination a.page-link:text-is('3')",
                "wait_after": "#o_wsale_pager .page-item.active:has-text('3')",
            },
            {"eval": address_bar_js(last, 200), "caption": "Page 3 is the last real one", "hold": 2000},
            {"caption": "A crawler asks for page 4", "eval": f"window.location.assign({beyond!r})"},
            {"wait": "img[src*='404.svg']", "eval": address_bar_js(beyond, 404)},
            {"caption": "It now gets a 404 instead of page 3 again", "move": "#wrap h2", "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
