# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Cod intern de produs în magazinul online" — generate în timpul
# testelor, în limba RO (fișa) și EN (readme/USAGE.md).
#
# Fluxul: setările Căutare produs, linkul /shop/product-code/<cod> pe un produs simplu și pe
# codul unei variante, codul sub numele produsului în magazin, sugestiile căutării cu codul în
# față, o listă de coduri lipite în căutare și un cod scris cu spații.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_website_product_code,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_product_code:TestProductCodeScreenshots \
#       --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# în 20.0 id-ul blocului de setări nu ajunge în pagină: ancora e prima setare a blocului
SETTINGS = "div[name='website_search_exact_phrase']"
SEARCH_FORM = "form.o_wsale_products_searchbar_form"
SEARCH_INPUT = f"{SEARCH_FORM} input[name='search']"
GRID = ".o_wsale_products_grid_table_wrapper"
PASTED_CODES = "PF-20481 PF-20482 PF-20483 PF-20484"
SPACED_CODE = "352 030 15 97"

# blocul Căutare produs sus, cu titlul lui în cadru
SCROLL_TO_SETTINGS = f"""() => {{
    const block = document.querySelector("{SETTINGS}").closest('.o_settings_container');
    (block.previousElementSibling || block).scrollIntoView({{block: 'start'}});
}}"""

# bulina evidențierii stă în colțul stâng-sus: codul se mută puțin la dreapta, ca să nu fie acoperit
PAD_CODES = """() => document.querySelectorAll("span[itemprop='productID']").forEach((el) => {
    el.style.display = 'inline-block';
    el.style.paddingLeft = '14px';
})"""

# scrie un început de cod în căutarea magazinului și așteaptă sugestiile
TYPE_IN_SEARCH = f"""async () => {{
    const input = document.querySelector("{SEARCH_INPUT}");
    input.focus();
    input.value = "PF-2048";
    input.dispatchEvent(new Event("input", {{bubbles: true}}));
    for (let i = 0; i < 40; i++) {{
        if (document.querySelector("{SEARCH_FORM} .o_dropdown_menu ul a")) {{
            return;
        }}
        await new Promise((resolve) => setTimeout(resolve, 250));
    }}
}}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductCodeScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_product_code"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        env.ref("base.group_user").write({"implied_ids": [Command.link(env.ref("product.group_product_variant").id)]})
        cls.website = env["website"].search([], limit=1)
        lang_ro = env.ref("base.lang_ro")
        lang_en = env.ref("base.lang_en")
        cls.website.write(
            {
                "name": "Magazin Piese Demo",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
                # patru produse pe rând: lista de coduri lipite încape pe un singur rând
                "shop_ppr": 4,
            }
        )
        # căutarea termenului întreg, ca setările să arate și pragul codurilor de sine stătătoare
        env["ir.config_parameter"].sudo().set_bool("website_search.exact_phrase", True)
        cls.settings_action = env.ref("website.action_website_configuration")
        # doar produsele seedate apar în magazin
        env["product.template"].search([("is_published", "=", True)]).is_published = False

        cls.filter = cls._product("Filtru ulei motor", "Engine oil filter", 48.0, "FU-10245")
        cls.length = env["product.attribute"].create(
            {
                "name": "Lungime",
                "display_type": "radio",
                "create_variant": "always",
                "value_ids": [Command.create({"name": "1000 mm"}), Command.create({"name": "1200 mm"})],
            }
        )
        cls.length.update_field_translations("name", {"ro_RO": "Lungime", "en_US": "Length"})
        cls.belt = cls._product("Curea transmisie", "Drive belt", 135.0, False, cls.length)
        for variant in cls.belt.product_variant_ids:
            size = variant.product_template_attribute_value_ids.name.split()[0]
            variant.default_code = f"CT-{size}"
        cls.belt_1200 = cls.belt.product_variant_ids.filtered(lambda v: v.default_code == "CT-1200")
        for index, (name_ro, name_en) in enumerate(
            [
                ("Plăcuțe frână față", "Front brake pads"),
                ("Plăcuțe frână spate", "Rear brake pads"),
                ("Disc frână față", "Front brake disc"),
                ("Senzor uzură plăcuțe", "Pad wear sensor"),
            ],
            start=1,
        ):
            cls._product(name_ro, name_en, 90.0 + 10 * index, f"PF-2048{index}")
        cls._product("Bucșă pivot", "Pivot bushing", 62.0, SPACED_CODE)
        # produse care conțin doar câte un grup al codului cu spații
        cls._product("Garnitură capac 352", "Cover gasket 352", 18.0, "GC-35210")
        cls._product("Șaibă 15 mm", "Washer 15 mm", 3.5, "SB-01597")
        # are toate grupurile lungi ale codului, risipite: apare fără Caută termenul întreg, nu și cu ea
        cls._product("Suport 352 030", "Bracket 352 030", 27.0, "SP-77001")

    @classmethod
    def _product(cls, name_ro, name_en, price, code, attribute=None):
        values = {
            "name": name_ro,
            "type": "consu",
            "list_price": price,
            "sale_ok": True,
            "is_published": True,
            "website_id": cls.website.id,
        }
        if code:
            values["default_code"] = code
        if attribute:
            values["attribute_line_ids"] = [
                Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids.ids)]})
            ]
        product = cls.env["product.template"].create(values)
        product.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return product

    @staticmethod
    def _path(path):
        return {"ro_RO": path, "en_US": f"/en{path}"}

    def _settings_shots(self):
        return [
            # 1. Website → Configurare → Setări, blocul Căutare produs
            {
                "url": f"action={self.settings_action.id}",
                "name": "01_setari_cautare_produs.png",
                "wait": SETTINGS,
                "timeout": 60000,
                "settle": 2000,
                "eval": SCROLL_TO_SETTINGS,
                "highlight": [
                    "div[name='website_search_exact_phrase']",
                    "div[name='website_search_multi_code_min_terms']",
                    "div[name='website_search_min_term_length']",
                ],
            },
        ]

    def _shots(self):
        return [
            # 2. linkul pe codul unui produs simplu: pagina produsului, cu Cod: sub nume
            {
                "path": self._path("/shop/product-code/FU-10245"),
                "name": "02_link_cod_produs.png",
                "eval": PAD_CODES,
                "wait": "span[itemprop='productID']",
                "settle": 2000,
                "highlight": ["span[itemprop='productID']"],
            },
            # 3. linkul pe codul unei variante: pagina produsului, cu varianta 1200 mm aleasă
            {
                "path": self._path("/shop/product-code/CT-1200"),
                "name": "03_link_cod_varianta.png",
                "wait": "ul.js_add_cart_variants input:checked",
                "settle": 2000,
                "highlight": ["ul.js_add_cart_variants"],
            },
            # 4. magazinul: codul sub numele fiecărui produs
            {
                "path": self._path("/shop"),
                "name": "04_magazin_cod_sub_nume.png",
                "eval": PAD_CODES,
                "wait": GRID,
                "settle": 2500,
                "highlight": [f"{GRID} span[itemprop='productID']"],
            },
            # 5. sugestiile căutării: codul în fața numelui
            {
                "path": self._path("/shop"),
                "name": "05_sugestii_cautare_cod.png",
                "wait": SEARCH_INPUT,
                "eval": TYPE_IN_SEARCH,
                "eval_wait": 500,
                "settle": 1500,
                "highlight": [f"{SEARCH_FORM} .o_dropdown_menu"],
            },
            # 6. o listă de coduri lipite: toate produsele găsite
            {
                "path": self._path(f"/shop?search={PASTED_CODES.replace(' ', '+')}"),
                "name": "06_cautare_lista_coduri.png",
                "wait": GRID,
                "settle": 2500,
                "highlight": [SEARCH_FORM, GRID],
            },
            # 7. un cod scris cu spații: doar produsul cu acel cod
            {
                "path": self._path(f"/shop?search={SPACED_CODE.replace(' ', '+')}"),
                "name": "07_cautare_cod_cu_spatii.png",
                "wait": GRID,
                "settle": 2500,
                "highlight": [SEARCH_FORM, GRID],
            },
        ]

    def _capture(self, lang):
        # setările într-un cadru scurt: doar blocul Căutare produs, fără setările altor module
        self.capture_screenshots(self._settings_shots(), viewport=(1600, 720), hide_systray=True, lang=lang)
        self.capture_screenshots(self._shots(), viewport=(1600, 950), hide_systray=True, lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")
