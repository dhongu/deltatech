# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Categorii eCommerce arhivabile și arbore de categorii încărcat
# la cerere" — generate în timpul testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus
# GIF-ul demo (EN).
#
# Fluxul: arhivarea unei categorii din lista categoriilor eCommerce, regăsirea și restaurarea
# unei categorii arhivate (filtru personalizat „Activ" nesetat), apoi magazinul: arborele de
# categorii pliabil, fără categoria arhivată, cu o ramură deschisă la cerere.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_website_category,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_category:TestWebsiteCategoryScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Selectează rândul categoriei și deschide meniul Acțiuni (rotița) din bara de control.
SELECT_AND_OPEN_ACTIONS_JS = """async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const waitFor = async (sel) => {
        for (let i = 0; i < 60 && !document.querySelector(sel); i++) { await sleep(100); }
        return document.querySelector(sel);
    };
    await waitFor(".o_data_row");
    const rows = [...document.querySelectorAll(".o_data_row")];
    // rândul după nume; dacă nu se găsește, primul rând al listei
    const row = rows.find((r) => r.innerText.includes("%(row)s")) || rows[0];
    row.querySelector(".o_list_record_selector input").click();
    await sleep(800);
    (await waitFor(".o_cp_action_menus button")).click();
    await waitFor(".o-dropdown--menu .o-dropdown-item");
    await sleep(400);
}"""

# Deschide „Filtru personalizat" și scrie domeniul `active = False` în editorul de cod (modul
# debug); editorul vizual de deasupra arată aceeași regulă: „Activ" nu este setat.
CUSTOM_FILTER_JS = """async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const waitFor = async (sel) => {
        for (let i = 0; i < 60 && !document.querySelector(sel); i++) { await sleep(100); }
        return document.querySelector(sel);
    };
    (await waitFor(".o_searchview_dropdown_toggler")).click();
    (await waitFor(".o_add_custom_filter")).click();
    const area = await waitFor(".modal .o_domain_selector_debug_container textarea");
    area.value = '[("active", "=", False)]';
    area.dispatchEvent(new Event("input", {bubbles: true}));
    area.dispatchEvent(new Event("change", {bubbles: true}));
    await sleep(800);
    // editorul de cod e vizibil doar în modul dezvoltator: nu apare în capturi
    const style = document.createElement("style");
    style.textContent = ".o_domain_selector_debug_container {display: none !important}";
    document.head.appendChild(style);
    await sleep(300);
}"""

APPLY_FILTER_JS = """async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    document.querySelector(".modal-footer .btn-primary").click();
    for (let i = 0; i < 60 && document.querySelector(".modal"); i++) { await sleep(100); }
    await sleep(800);
}"""


def _chain_js(*functions):
    """Rulează pe rând funcțiile JS asincrone date ca text."""
    calls = " ".join(f"await ({function})();" for function in functions)
    return f"async () => {{ {calls} }}"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestWebsiteCategoryScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_category"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        cls.website = cls.env["website"].search([], limit=1)
        lang_ro = cls.env.ref("base.lang_ro")
        lang_en = cls.env.ref("base.lang_en")
        cls.website.write(
            {
                "name": "Magazin Demo Textile",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        # coloana de categorii din stânga, în varianta pliabilă (arborele încărcat la cerere)
        cls.env.ref("website_sale.products_categories").active = True
        cls.env.ref("website_sale.option_collapse_products_categories").active = True
        # produsele existente (și cele nepublicate, pe care administratorul le vede în magazin)
        # nu intră în capturi
        cls.env["product.template"].search([("sale_ok", "=", True)]).write({"is_published": False, "sale_ok": False})
        # categoriile existente nu intră în capturi
        cls.env["product.public.category"].search([]).active = False

        cls.clothing = cls._category("Îmbrăcăminte", "Clothing")
        cls.tshirts = cls._category("Tricouri", "T-shirts", cls.clothing)
        cls.hoodies = cls._category("Hanorace", "Hoodies", cls.clothing)
        cls.footwear = cls._category("Încălțăminte", "Footwear")
        cls.sneakers = cls._category("Sneakers", "Sneakers", cls.footwear)
        cls.sandals = cls._category("Sandale", "Sandals", cls.footwear)
        # categoria temporară care urmează să fie arhivată (pasul 1)
        cls.black_friday = cls._category("Promoții Black Friday", "Black Friday deals")
        # categoria arhivată mai demult, de restaurat (pașii 2–3)
        cls.summer = cls._category("Colecția vară 2025", "Summer 2025 collection")
        cls._product("Tricou bumbac", "Cotton T-shirt", 59.0, cls.tshirts | cls.black_friday)
        cls._product("Hanorac cu glugă", "Hooded sweatshirt", 149.0, cls.hoodies)
        cls._product("Sneakers alergare", "Running sneakers", 289.0, cls.sneakers | cls.black_friday)
        cls._product("Sandale piele", "Leather sandals", 189.0, cls.sandals | cls.summer)
        cls.summer.active = False

    @classmethod
    def _category(cls, name_ro, name_en, parent=None):
        category = cls.env["product.public.category"].create(
            {"name": name_ro, "parent_id": parent and parent.id, "website_id": cls.website.id}
        )
        category.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return category

    @classmethod
    def _product(cls, name_ro, name_en, price, categories):
        product = cls.env["product.template"].create(
            {
                "name": name_ro,
                "type": "consu",
                "list_price": price,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
                "public_categ_ids": [Command.set(categories.ids)],
            }
        )
        product.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return product

    def _list_url(self):
        action = self.env.ref("website_sale.product_public_category_action")
        menu = self.env.ref("website.menu_website_configuration")
        return f"action={action.id}&menu_id={menu.id}&model=product.public.category&view_type=list"

    def _shots(self):
        footwear = f".products_categories #o_wsale_cat_accordion_{self.footwear.id}"
        footwear_toggle = f".products_categories #o_wsale_cat_accordion_title_{self.footwear.id}"
        debug_list = "/odoo/ecommerce-categories?debug=1"
        return [
            # 1. lista categoriilor: categoria selectată și comanda Arhivează din meniul Acțiuni
            {
                "url": self._list_url(),
                "name": "01_categorii_arhivare.png",
                "wait": ".o_data_row",
                "eval": {
                    "ro_RO": SELECT_AND_OPEN_ACTIONS_JS % {"row": "Promoții Black Friday"},
                    "en_US": SELECT_AND_OPEN_ACTIONS_JS % {"row": "Black Friday deals"},
                },
                "eval_wait": 600,
                "highlight": {
                    "ro_RO": [".o_data_row.o_data_row_selected", ".o-dropdown-item:text-is('Arhivează')"],
                    "en_US": [".o_data_row.o_data_row_selected", ".o-dropdown-item:text-is('Archive')"],
                },
            },
            # 2. filtrul personalizat care arată categoriile arhivate: „Activ" nu este setat
            {
                "path": {"ro_RO": debug_list, "en_US": debug_list},
                "name": "02_filtru_categorii_arhivate.png",
                "wait": ".o_data_row",
                "eval": CUSTOM_FILTER_JS,
                "eval_wait": 600,
                "highlight": [".modal .o_domain_selector .o_tree_editor", ".modal-footer .btn-primary"],
            },
            # 3. categoria arhivată găsită, cu comanda Dezarhivează
            {
                "path": {"ro_RO": debug_list, "en_US": debug_list},
                "name": "03_categorii_dezarhivare.png",
                "wait": ".o_data_row",
                "eval": {
                    "ro_RO": _chain_js(
                        CUSTOM_FILTER_JS, APPLY_FILTER_JS, SELECT_AND_OPEN_ACTIONS_JS % {"row": "Colecția vară 2025"}
                    ),
                    "en_US": _chain_js(
                        CUSTOM_FILTER_JS, APPLY_FILTER_JS, SELECT_AND_OPEN_ACTIONS_JS % {"row": "Summer 2025"}
                    ),
                },
                "eval_wait": 600,
                "highlight": {
                    "ro_RO": [".o_data_row.o_data_row_selected", ".o-dropdown-item:text-is('Dezarhivează')"],
                    "en_US": [".o_data_row.o_data_row_selected", ".o-dropdown-item:text-is('Unarchive')"],
                },
            },
            # 4. magazinul: arborele pliat, fără Black Friday (arhivată), cu Colecția vară 2025 (restaurată)
            {
                "path": {"ro_RO": "/shop", "en_US": "/en/shop"},
                "name": "04_magazin_arbore_categorii.png",
                "wait": ".products_categories",
                "settle": 2500,
                "highlight": [".products_categories"],
            },
            # 5. ramura Încălțăminte deschisă: subcategoriile vin de la server abia acum
            {
                "path": {"ro_RO": "/shop", "en_US": "/en/shop"},
                "name": "05_magazin_ramura_deschisa.png",
                "wait": ".products_categories",
                "click_btn": footwear_toggle,
                "wait_after": f"{footwear} li",
                "settle": 2000,
                "highlight": [footwear_toggle, footwear],
            },
        ]

    def _capture(self, **kwargs):
        shots = self._shots()
        # pașii 1–3 pornesc de la starea inițială; magazinul (pașii 4–5) arată starea de după ei:
        # Promoții Black Friday arhivată, Colecția vară 2025 restaurată
        self.capture_screenshots(shots[:3], viewport=(1920, 1000), hide_systray=True, **kwargs)
        self.black_friday.active = False
        self.summer.active = True
        self.env.flush_all()
        self.capture_screenshots(shots[3:], viewport=(1920, 1000), hide_systray=True, **kwargs)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        footwear = f".products_categories #o_wsale_cat_accordion_{self.footwear.id}"
        footwear_toggle = f".products_categories #o_wsale_cat_accordion_title_{self.footwear.id}"
        return [
            {"goto": self._list_url(), "wait": ".o_data_row"},
            {"caption": "A seasonal category is no longer needed"},
            {
                "click": ".o_data_row:has-text('Black Friday deals') .o_list_record_selector input",
                "wait_after": ".o_cp_action_menus .dropdown-toggle",
            },
            {"caption": "Archive it instead of deleting it"},
            {"click": ".o_cp_action_menus .dropdown-toggle", "wait_after": ".o-dropdown-item:has-text('Archive')"},
            {"click": ".o-dropdown-item:has-text('Archive')", "wait_after": ".modal-footer .btn-primary"},
            {"click": ".modal-footer .btn-primary", "hold": 1500},
            {"path": "/en/shop", "wait": ".products_categories"},
            {"caption": "The shop menu no longer lists it", "move": ".products_categories", "hold": 2000},
            {"caption": "Branches load only when opened", "click": footwear_toggle, "wait_after": f"{footwear} li"},
            {"move": footwear, "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
