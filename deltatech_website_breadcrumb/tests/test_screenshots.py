# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Firul de navigare pe categorii în pagina produsului" — generate în
# timpul testelor, în RO (fișa) și EN (static/description/en/, pentru readme/USAGE.md), plus GIF-ul
# demo (EN, pagina de Apps).
#
# Fluxul: setarea „Numele produsului în firul de navigare", categoriile de magazin ale produsului,
# pagina produsului cu firul complet, produsul fără categorie și firul fără numele produsului.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_breadcrumb,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_breadcrumb:TestBreadcrumbScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Setările: aduce în ecran setarea modulului
SCROLL_SETTING_JS = """async () => {
    const el = document.querySelector("#breadcrumb_show_product_name_setting");
    el.scrollIntoView({block: "center"});
    await new Promise((r) => setTimeout(r, 800));
}"""

BREADCRUMB = "#product_detail ol.breadcrumb, ol.breadcrumb"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestBreadcrumbScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_breadcrumb"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        cls.website = cls.env["website"].get_current_website()
        lang_ro = cls.env.ref("base.lang_ro")
        lang_en = cls.env.ref("base.lang_en")
        # magazinul în română, cu engleza ca a doua limbă (capturile EN pentru USAGE.md)
        cls.website.write(
            {
                "name": "Magazin Demo Electro",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
                "breadcrumb_show_product_name": True,
            }
        )
        # o singură listă de prețuri, în RON, fără reducerile listelor demo (BeNeLux etc.)
        Pricelist = cls.env["product.pricelist"].sudo()
        Pricelist.search([]).active = False
        Pricelist.create(
            {"name": "Listă standard", "currency_id": cls.env.company.currency_id.id, "website_id": cls.website.id}
        )
        Category = cls.env["product.public.category"]
        cls.cat_root = Category.create({"name": "Electronice"})
        cls.cat_root.update_field_translations("name", {"ro_RO": "Electronice", "en_US": "Electronics"})
        cls.cat_tv = Category.create({"name": "Accesorii TV", "parent_id": cls.cat_root.id})
        cls.cat_tv.update_field_translations("name", {"ro_RO": "Accesorii TV", "en_US": "TV accessories"})
        cls.cat_cable = Category.create({"name": "Cabluri", "parent_id": cls.cat_tv.id})
        cls.cat_cable.update_field_translations("name", {"ro_RO": "Cabluri", "en_US": "Cables"})
        cls.product = cls._create_product("Cablu HDMI 2 m", "HDMI cable 2 m", "CBL-HDMI2", 42.0, cls.cat_cable)
        cls.product_lonely = cls._create_product("Card cadou 100 lei", "Gift card 100 lei", "CARD-100", 100.0, Category)

    @classmethod
    def _create_product(cls, name_ro, name_en, code, price, categories):
        product = cls.env["product.template"].create(
            {
                "name": name_ro,
                "default_code": code,
                "type": "consu",
                "list_price": price,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
                "public_categ_ids": [Command.set(categories.ids)],
                "taxes_id": [Command.clear()],
            }
        )
        product.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return product

    def _page(self, product):
        url = product.website_url
        return {"ro_RO": url, "en_US": f"/en{url}"}

    def _shots(self):
        product_form = f"id={self.product.id}&model=product.template&view_type=form"
        return [
            # 1. setarea modulului, în Setări > eCommerce
            {
                "url": "action=website.action_website_configuration",
                "name": "01_setari_fir_navigare.png",
                "wait": "#breadcrumb_show_product_name_setting",
                "timeout": 40000,
                "eval": SCROLL_SETTING_JS,
                "eval_wait": 1000,
                "highlight": ["#breadcrumb_show_product_name_setting"],
            },
            # 2. produsul: categoriile de magazin, din care se construiește firul
            {
                "url": product_form,
                "name": "02_produs_categorii_magazin.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Vânzări", "en_US": "Sales"},
                # după click pe tab, câmpul apare abia după randare: așteptăm înainte de evidențiere
                # eticheta categoriei întreagă (altfel e scurtată cu „…")
                "eval": """async () => {
                    await new Promise((r) => setTimeout(r, 1500));
                    document.querySelectorAll("div[name='public_categ_ids'] .o_tag, div[name='public_categ_ids'] .o_tag *")
                        .forEach((e) => { e.style.maxWidth = 'none'; });
                }""",
                "highlight": ["div[name='public_categ_ids']"],
            },
            # 3. pagina produsului: Produse > Electronice > Accesorii TV > Cabluri > Cablu HDMI 2 m
            {
                "path": self._page(self.product),
                "name": "03_pagina_produs_fir_complet.png",
                "wait": "#product_detail",
                "settle": 2500,
                "highlight": [BREADCRUMB],
            },
            # 4. produsul fără categorie: Produse > numele produsului
            {
                "path": self._page(self.product_lonely),
                "name": "04_produs_fara_categorie.png",
                "wait": "#product_detail",
                "settle": 2500,
                "highlight": [BREADCRUMB],
            },
        ]

    def _shots_without_name(self):
        return [
            # 5. setarea oprită: firul se termină cu categoria, titlul de dedesubt arată numele
            {
                "path": self._page(self.product),
                "name": "05_fir_fara_nume_produs.png",
                "wait": "#product_detail",
                "settle": 2500,
                "highlight": [BREADCRUMB, "#product_details h1"],
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True, lang=lang)
        self.website.breadcrumb_show_product_name = False
        self.capture_screenshots(self._shots_without_name(), viewport=(1920, 1000), hide_systray=True, lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    def _gif_steps(self):
        return [
            {"path": f"/en/shop/category/{self.env['ir.http']._slug(self.cat_cable)}", "wait": "#products_grid"},
            {"caption": "A customer opens a product from the shop"},
            {"click": "#products_grid a:has-text('HDMI cable 2 m')", "wait_after": "#product_detail", "hold": 800},
            {"caption": "The breadcrumb shows its whole category path"},
            {"move": "ol.breadcrumb", "hold": 2200},
            {"caption": "One click goes back to any parent category"},
            {"click": "ol.breadcrumb a:has-text('TV accessories')", "wait_after": "#products_grid", "hold": 2200},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
