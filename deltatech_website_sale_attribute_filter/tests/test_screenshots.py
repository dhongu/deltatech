# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Filtre de atribute după produsele afișate" — generate în timpul
# testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo (EN).
#
# Fluxul: atributul Culoare cu toate valorile lui (inclusiv una nefolosită), apoi magazinul:
# toate produsele, o categorie și o căutare, unde filtrele din stânga arată doar valorile
# produselor găsite, apoi o culoare bifată, cu celelalte culori păstrate; la final, setarea
# „Filtrare fără reîncărcarea paginii" și o listă filtrată după culoare și etichetă, fără reîncărcare.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_website_sale_attribute_filter,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_sale_attribute_filter:TestAttributeFilterScreenshots \
#       --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

FILTERS = "#wsale_products_attributes_collapse"
SETTING = "#shop_filter_no_reload_setting"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestAttributeFilterScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_sale_attribute_filter"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        cls.env.ref("base.group_user").write(
            {"implied_ids": [Command.link(cls.env.ref("product.group_product_variant").id)]}
        )
        cls.website = cls.env["website"].get_current_website()
        lang_ro = cls.env.ref("base.lang_ro")
        lang_en = cls.env.ref("base.lang_en")
        cls.website.write(
            {
                "name": "Magazin Demo Textile",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        # coloana de categorii din stânga, ca să se vadă unde se află vizitatorul
        cls.env.ref("website_sale.products_categories").active = True
        # doar produsele seedate apar în magazin
        cls.env["product.template"].search([("is_published", "=", True)]).is_published = False

        cls.color = cls._attribute(
            "Culoare",
            "Colour",
            "color",
            [
                ("Roșu", "Red", "#d32f2f"),
                ("Albastru", "Blue", "#1e63c4"),
                ("Negru", "Black", "#212121"),
                ("Alb", "White", "#ffffff"),
                # valoare definită, dar folosită de niciun produs
                ("Verde", "Green", "#2e7d32"),
            ],
        )
        cls.size = cls._attribute(
            "Mărime",
            "Size",
            "radio",
            [("S", "S", None), ("M", "M", None), ("L", "L", None), ("XL", "XL", None), ("XXL", "XXL", None)],
        )
        cls.tshirts = cls._category("Tricouri", "T-shirts")
        cls.hoodies = cls._category("Hanorace", "Hoodies")
        red, blue, black, white = (cls._value(cls.color, n) for n in ("Roșu", "Albastru", "Negru", "Alb"))
        cls.red = red
        s, m, size_l, xl = (cls._value(cls.size, n) for n in ("S", "M", "L", "XL"))
        cls._product("Tricou bumbac", "Cotton T-shirt", 59.0, cls.tshirts, [(cls.color, red | blue), (cls.size, s | m)])
        sport = cls._product("Tricou sport", "Sports T-shirt", 79.0, cls.tshirts, [(cls.color, red), (cls.size, m)])
        hoodie = cls._product(
            "Hanorac cu glugă",
            "Hooded sweatshirt",
            149.0,
            cls.hoodies,
            [(cls.color, black | white), (cls.size, size_l | xl)],
        )
        cls.tag = cls.env["product.tag"].create({"name": "Ofertă"})
        cls.tag.update_field_translations("name", {"ro_RO": "Ofertă", "en_US": "On sale"})
        cls.tagged_products = sport | hoodie

    @classmethod
    def _attribute(cls, name_ro, name_en, display_type, values):
        attribute = cls.env["product.attribute"].create(
            {
                "name": name_ro,
                "display_type": display_type,
                "create_variant": "always",
                "value_ids": [Command.create({"name": ro, "html_color": color}) for ro, _en, color in values],
            }
        )
        attribute.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        for value, (ro, en, _color) in zip(attribute.value_ids, values, strict=True):
            value.update_field_translations("name", {"ro_RO": ro, "en_US": en})
        return attribute

    @classmethod
    def _value(cls, attribute, name_ro):
        return attribute.value_ids.with_context(lang="ro_RO").filtered(lambda v: v.name == name_ro)

    @classmethod
    def _category(cls, name_ro, name_en):
        category = cls.env["product.public.category"].create({"name": name_ro})
        category.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return category

    @classmethod
    def _product(cls, name_ro, name_en, price, category, lines):
        product = cls.env["product.template"].create(
            {
                "name": name_ro,
                "type": "consu",
                "list_price": price,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
                "public_categ_ids": [Command.set(category.ids)],
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(values.ids)]})
                    for attribute, values in lines
                ],
            }
        )
        product.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return product

    def _shop_path(self, path):
        return {"ro_RO": path, "en_US": f"/en{path}"}

    def _category_path(self, category):
        return f"/shop/category/{self.env['ir.http']._slug(category)}"

    def _shots(self):
        action = self.env.ref("product.attribute_action")
        menu = self.env.ref("website.menu_website_configuration")
        return [
            # 1. atributul Culoare: cinci valori, dintre care Verde nu e pe niciun produs
            {
                "url": f"action={action.id}&menu_id={menu.id}&id={self.color.id}"
                "&model=product.attribute&view_type=form",
                "name": "01_atribut_valori.png",
                "wait": "div[name='value_ids'] .o_data_row",
                "highlight": ["div[name='display_type']", "div[name='value_ids']"],
                # bifa „Căutabil" a modulului deltatech_product_attribute_search, dacă e instalat
                "hide_fields": ["search_ok"],
            },
            # 2. toate produsele: filtrele arată doar valorile folosite (fără Verde și XXL)
            {
                "path": self._shop_path("/shop"),
                "name": "02_magazin_toate_produsele.png",
                "wait": FILTERS,
                "settle": 2500,
                "highlight": [FILTERS],
            },
            # 3. categoria Tricouri: doar Roșu, Albastru și mărimile S, M
            {
                "path": self._shop_path(self._category_path(self.tshirts)),
                "name": "03_categorie_valori_filtrate.png",
                "wait": FILTERS,
                "settle": 2500,
                "highlight": [".wsale_products_categories_list a.text-decoration-underline", FILTERS],
            },
            # 4. căutarea: doar valorile hanoracului găsit
            {
                "path": {"ro_RO": "/shop?search=hanorac", "en_US": "/en/shop?search=hooded"},
                "name": "04_cautare_valori_filtrate.png",
                "wait": FILTERS,
                "settle": 2500,
                "highlight": ["form.o_wsale_products_searchbar_form", FILTERS],
            },
            # 5. Roșu bifat: Culoare păstrează toate cele patru culori (se poate bifa a doua),
            #    Mărime se restrânge la mărimile produselor roșii (S, M)
            {
                "path": self._shop_path(f"/shop?attribute_values={self.color.id}-{self.red.id}"),
                "name": "05_doua_valori_acelasi_atribut.png",
                "wait": FILTERS,
                "settle": 2500,
                "highlight": [FILTERS],
            },
        ]

    def _shots_no_reload(self):
        action = self.env.ref("website.action_website_configuration")
        menu = self.env.ref("website.menu_website_configuration")
        # aceleași filtre există și în panoul mobil, ascuns pe desktop
        sidebar = "#products_grid_before"
        tag = f"{sidebar} input[name='tags'][value='{self.tag.id}']"
        return [
            # 6. setarea site-ului
            {
                "url": f"action={action.id}&menu_id={menu.id}&model=res.config.settings&view_type=form",
                "name": "06_setare_fara_reincarcare.png",
                "wait": SETTING,
                "timeout": 60000,
                "eval": f"document.querySelector('{SETTING}').scrollIntoView({{block: 'center'}})",
                "highlight": [SETTING],
            },
            # 7. Roșu este ales, apoi se bifează eticheta Ofertă: lista se schimbă pe loc
            {
                "path": self._shop_path(f"/shop?attribute_values={self.color.id}-{self.red.id}"),
                "name": "07_filtrare_fara_reincarcare.png",
                # un clic dat înainte de pornirea interacțiunilor bifează eticheta fără să filtreze
                "wait": f"body[is-ready='true'] {FILTERS}",
                "click_btn": tag,
                # Tricou bumbac nu are eticheta: dispare când lista este cea filtrată
                "wait_after": {
                    "ro_RO": "#products_grid:not(:has-text('Tricou bumbac'))",
                    "en_US": "#products_grid:not(:has-text('Cotton T-shirt'))",
                },
                "settle": 2500,
                "highlight": [
                    FILTERS,
                    f"{sidebar} #o_wsale_tags_option_inner",
                    f"{sidebar} #o_wsale_price_range_option",
                ],
            },
        ]

    def _capture(self, **kwargs):
        kwargs.update(viewport=(1920, 1000), hide_systray=True)
        self.capture_screenshots(self._shots(), **kwargs)
        # eticheta, prețul și opțiunea apar doar pe ultimele ecrane
        self.website.shop_filter_no_reload = True
        self.tagged_products.product_tag_ids = self.tag
        for name in ("filter_products_price", "filter_products_tags"):
            self.env.ref(f"website_sale.{name}").active = True
        self.capture_screenshots(self._shots_no_reload(), **kwargs)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        tshirts = self._category_path(self.tshirts)
        return [
            {"path": "/en/shop", "wait": FILTERS},
            {"caption": "Filters list only values the shop uses", "move": FILTERS, "hold": 2200},
            {"caption": "Open a category", "click": f".wsale_products_categories_list a[href*='{tshirts}']"},
            {"wait": FILTERS, "hold": 400},
            {"caption": "Only the colours and sizes of its products", "move": FILTERS, "hold": 2500},
            {"path": "/en/shop", "wait": FILTERS},
            {"caption": "Search, and the filters follow the results"},
            {"type": "hooded", "into": "form.o_wsale_products_searchbar_form input[name='search']", "clear": True},
            {"press": "Enter", "wait_after": "form.o_wsale_products_searchbar_form input[value='hooded']"},
            {"move": FILTERS, "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
