# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Valori de atribut ascunse în magazinul online" — generate în
# timpul testelor, în RO (fișa) și EN (static/description/en/, pentru readme/USAGE.md), plus GIF-ul
# demo (EN, pagina de Apps).
#
# Fluxul: atributul „Culoare" cu valoarea „Roșu" ascunsă, produsul cu toate cele trei culori în
# backend, pagina produsului din magazin fără „Roșu", tabelul Specificații fără „Roșu" (modulul
# punte deltatech_website_sale_attributes_comparison), apoi limitarea: filtrele din magazin arată
# încă valoarea ascunsă.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_sale_attributes,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_sale_attributes:TestAttributeValuesScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

VARIANTS = "#product_detail ul.js_add_cart_variants"
# lista din magazin: pagina sus, ca filtrele din stânga să nu intre sub antetul fix
SCROLL_TOP_JS = "() => window.scrollTo(0, 0)"
# listele din formular: fără overflow, ca bulina evidențierii să nu fie tăiată de marginea tabelului;
# după click pe tab, lista apare abia după randare
LIST_OVERFLOW_JS = """async () => {
    await new Promise((r) => setTimeout(r, 1500));
    document.querySelectorAll('.o_list_renderer, .o_field_x2many, .o_list_table, tbody, tr, td')
        .forEach((e) => { e.style.overflow = 'visible'; });
}"""
# pagina produsului: aduce în ecran tabelul Specificații (website_sale_comparison)
SCROLL_SPECS_JS = """async () => {
    const el = document.querySelector("#product_full_spec");
    if (el) { el.scrollIntoView({block: "center"}); }
    await new Promise((r) => setTimeout(r, 800));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestAttributeValuesScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_sale_attributes"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        cls.website = env["website"].get_current_website()
        lang_ro = env.ref("base.lang_ro")
        lang_en = env.ref("base.lang_en")
        cls.website.write(
            {
                "name": "Magazin Demo Electro",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        # o singură listă de prețuri, în RON, fără reducerile listelor demo (BeNeLux etc.)
        Pricelist = cls.env["product.pricelist"].sudo()
        Pricelist.search([]).active = False
        Pricelist.create(
            {"name": "Listă standard", "currency_id": cls.env.company.currency_id.id, "website_id": cls.website.id}
        )
        # variantele de produs (tabul „Atribute și variante" și meniul Atribute)
        admin = env.ref("base.user_admin")
        admin.group_ids = [Command.link(env.ref("product.group_product_variant").id)]

        cls.attribute = env["product.attribute"].create(
            {"name": "Culoare", "create_variant": "always", "display_type": "pills"}
        )
        cls.attribute.update_field_translations("name", {"ro_RO": "Culoare", "en_US": "Color"})
        Value = env["product.attribute.value"]
        cls.values = Value
        for name_ro, name_en, visibility in (
            ("Negru", "Black", "visible"),
            ("Alb", "White", "visible"),
            ("Roșu", "Red", "hidden"),
        ):
            value = Value.create({"name": name_ro, "attribute_id": cls.attribute.id, "visibility": visibility})
            value.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
            cls.values |= value
        cls.value_hidden = cls.values[2]

        cls.category = env["product.public.category"].create({"name": "Huse telefon"})
        cls.category.update_field_translations("name", {"ro_RO": "Huse telefon", "en_US": "Phone cases"})
        cls.product = env["product.template"].create(
            {
                "name": "Husă silicon",
                "default_code": "HUSA-SIL",
                "type": "consu",
                "list_price": 49.0,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
                "public_categ_ids": [Command.set(cls.category.ids)],
                "taxes_id": [Command.clear()],
                "attribute_line_ids": [
                    Command.create({"attribute_id": cls.attribute.id, "value_ids": [Command.set(cls.values.ids)]})
                ],
            }
        )
        cls.product.update_field_translations("name", {"ro_RO": "Husă silicon", "en_US": "Silicone case"})

    def _attribute_url(self):
        action = self.env.ref("product.attribute_action")
        menu = self.env.ref("website.menu_website_configuration")
        return f"action={action.id}&menu_id={menu.id}&id={self.attribute.id}&model=product.attribute&view_type=form"

    def _shots(self):
        category_path = f"/shop/category/{self.env['ir.http']._slug(self.category)}"
        url = self.product.website_url
        menu_id = self.env.ref("website.menu_website_configuration").id
        return [
            # 1. atributul: coloana Vizibilitate pe valori, Roșu ascuns
            {
                "url": self._attribute_url(),
                "name": "01_atribut_vizibilitate_valori.png",
                "wait": ".o_form_view",
                "eval": LIST_OVERFLOW_JS,
                "highlight": [f".o_data_row:nth-child({len(self.values)}) td[name='visibility']"],
            },
            # 2. produsul în backend: toate cele trei culori rămân pe linia de atribut
            {
                "url": f"id={self.product.id}&model=product.template&view_type=form&menu_id={menu_id}",
                "name": "02_produs_variante_backend.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Atribute & variante", "en_US": "Attributes & Variants"},
                "eval": LIST_OVERFLOW_JS,
                "highlight": ["div[name='attribute_line_ids'] td[name='value_ids']"],
            },
            # 3. pagina produsului: selectorul de variante fără Roșu
            {
                "path": {"ro_RO": url, "en_US": f"/en{url}"},
                "name": "03_pagina_produs_fara_valoare.png",
                "wait": "#product_detail",
                "settle": 2500,
                "highlight": [VARIANTS],
            },
            # 4. tabelul Specificații de pe pagina produsului, fără valoarea ascunsă (cu modulul punte
            # deltatech_website_sale_attributes_comparison, instalat automat)
            {
                "path": {"ro_RO": url, "en_US": f"/en{url}"},
                "name": "04_specificatii_fara_valoare.png",
                "wait": "#product_detail",
                "settle": 2500,
                "eval": SCROLL_SPECS_JS,
                "highlight": {
                    "ro_RO": ["#product_specifications tr:has-text('Culoare')"],
                    "en_US": ["#product_specifications tr:has-text('Color')"],
                },
            },
            # 5. limitare: filtrele din lista magazinului arată încă valoarea ascunsă
            {
                "path": {"ro_RO": category_path, "en_US": f"/en{category_path}"},
                "name": "05_filtre_magazin_limitare.png",
                "wait": "#products_grid",
                "settle": 2500,
                "eval": SCROLL_TOP_JS,
                "highlight": {
                    "ro_RO": ["form.js_attributes label:has-text('Roșu'), form.js_attributes span:text-is('Roșu')"],
                    "en_US": ["form.js_attributes label:has-text('Red'), form.js_attributes span:text-is('Red')"],
                },
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        url = self.product.website_url
        return [
            {"goto": self._attribute_url(), "wait": ".o_form_view"},
            {"caption": "Each attribute value gets a Visibility"},
            {"move": "th[data-name='visibility']", "hold": 1500},
            {"caption": "Red is set to Hidden for the online shop"},
            {"move": f".o_data_row:nth-child({len(self.values)}) td[name='visibility']", "hold": 1800},
            {"path": f"/en{url}", "wait": "#product_detail"},
            {"caption": "On the product page only Black and White remain"},
            {"move": VARIANTS, "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
