# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Căutarea variantelor după valorile atributelor" — generate în
# timpul testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo (EN).
#
# Fluxul: atributul cu bifa „Căutabil", apoi câmpul de produs de pe o linie de cerere de ofertă
# (Achiziții), unde se tastează o valoare de atribut sau mai multe cuvinte amestecate, și la final
# un atribut scos din căutare.
#
# Modulul depinde doar de `product`; ecranele de comandă cer în plus modulul `purchase` în bază.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_product_attribute_search,purchase,deltatech_doc_screenshots \
#       --test-tags=/deltatech_product_attribute_search:TestAttributeSearchScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

LINE = "div[name='order_line']"
PRODUCT_INPUT = f"{LINE} .o_selected_row div[name='product_id'] input"

# Adaugă o linie pe cererea de ofertă și tastează textul în câmpul Produs, ca lista de
# sugestii a câmpului să fie deschisă pe captură.
TYPE_IN_LINE_JS = """async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    document.querySelector("%(line)s .o_field_x2many_list_row_add a").click();
    for (let i = 0; i < 40 && !document.querySelector("%(input)s"); i++) { await sleep(100); }
    const input = document.querySelector("%(input)s");
    input.focus();
    input.value = "%(text)s";
    input.dispatchEvent(new Event("input", {bubbles: true}));
    for (let i = 0; i < 40 && !document.querySelector(".o-autocomplete--dropdown-item"); i++) {
        await sleep(100);
    }
    await sleep(600);
}"""


def _type_js(text):
    return TYPE_IN_LINE_JS % {"line": LINE, "input": PRODUCT_INPUT, "text": text}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestAttributeSearchScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_attribute_search"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "purchase.order" not in cls.env:
            raise unittest.SkipTest("capturile cer modulul purchase în bază")
        cls.prepare_ro_company()
        # meniul Atribute și variantele cer grupul „Variante de produs"
        cls.env.ref("base.group_user").write(
            {"implied_ids": [Command.link(cls.env.ref("product.group_product_variant").id)]}
        )
        Attribute = cls.env["product.attribute"]
        cls.variety = cls._attribute("Soi", "Variety", ["Gala Mast", "Idared"])
        cls.size = cls._attribute("Calibru", "Size", ["70/75 mm", "80/85 mm"])
        # valori scurte, prea generale pentru căutare: atributul e scos din căutare
        cls.grade = cls._attribute("Clasă calitate", "Quality grade", ["I", "II"])
        cls.grade.search_ok = False
        cls.apples = cls._template(
            "Mere",
            "Apples",
            [
                (cls.variety, cls.variety.value_ids),
                (cls.size, cls.size.value_ids),
                (cls.grade, cls.grade.value_ids[:1]),
            ],
        )
        # Pere: un singur calibru, deci valoarea nu apare în numele variantei
        cls.pears = cls._template("Pere", "Pears", [(cls.size, cls.size.value_ids[:1])])
        Attribute.flush_model()
        cls.vendor = cls.env["res.partner"].create({"name": "Livada Verde SRL", "is_company": True})
        cls.rfq = cls.env["purchase.order"].create({"partner_id": cls.vendor.id})

    @classmethod
    def _attribute(cls, name_ro, name_en, values):
        attribute = cls.env["product.attribute"].create(
            {
                "name": name_ro,
                "create_variant": "always",
                "display_type": "radio",
                "value_ids": [Command.create({"name": value}) for value in values],
            }
        )
        attribute.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return attribute

    @classmethod
    def _template(cls, name_ro, name_en, lines):
        template = cls.env["product.template"].create(
            {
                "name": name_ro,
                "type": "consu",
                "purchase_ok": True,
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(values.ids)]})
                    for attribute, values in lines
                ],
            }
        )
        template.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return template

    def _attribute_url(self, attribute):
        action = self.env.ref("product.attribute_action")
        menu = self.env.ref("purchase.menu_purchase_root")
        return f"action={action.id}&menu_id={menu.id}&id={attribute.id}&model=product.attribute&view_type=form"

    def _rfq_url(self):
        action = self.env.ref("purchase.purchase_rfq")
        menu = self.env.ref("purchase.menu_purchase_root")
        return f"action={action.id}&menu_id={menu.id}&id={self.rfq.id}&model=purchase.order&view_type=form"

    def _shots(self):
        return [
            # 1. atributul Soi: bifa Căutabil, implicit activă
            {
                "url": self._attribute_url(self.variety),
                "name": "01_atribut_cautabil.png",
                "wait": "div[name='search_ok']",
                "highlight": [
                    {
                        "ro_RO": "label.o_form_label:has-text('Căutabil')",
                        "en_US": "label.o_form_label:has-text('Searchable')",
                    }
                ],
            },
            # 2. o valoare de atribut găsește variantele mai multor produse
            {
                "url": self._rfq_url(),
                "name": "02_cautare_dupa_valoare.png",
                "wait": f"{LINE} .o_field_x2many_list_row_add a",
                "eval": _type_js("70/75"),
                "eval_wait": 1200,
                "highlight": [".o-autocomplete--dropdown-menu"],
            },
            # 3. cuvinte amestecate: produs + soi + calibru dau o singură variantă
            {
                "url": self._rfq_url(),
                "name": "03_cautare_cuvinte_amestecate.png",
                "wait": f"{LINE} .o_field_x2many_list_row_add a",
                "eval": {"ro_RO": _type_js("mere gala 80"), "en_US": _type_js("apples gala 80")},
                "eval_wait": 1200,
                "highlight": [".o-autocomplete--dropdown-menu"],
            },
            # 4. atributul scos din căutare: Căutabil debifat
            {
                "url": self._attribute_url(self.grade),
                "name": "04_atribut_necautabil.png",
                "wait": "div[name='search_ok']",
                "highlight": [
                    {
                        "ro_RO": "label.o_form_label:has-text('Căutabil')",
                        "en_US": "label.o_form_label:has-text('Searchable')",
                    }
                ],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        line_add = f"{LINE} .o_field_x2many_list_row_add a"
        return [
            {"goto": self._attribute_url(self.variety), "wait": "div[name='search_ok']"},
            {"caption": "Attribute values become searchable", "move": "div[name='search_ok']", "hold": 1800},
            {"goto": self._rfq_url(), "wait": line_add},
            {"caption": "On an order line, type a size"},
            {"click": line_add, "wait_after": PRODUCT_INPUT},
            {"type": "70/75", "into": PRODUCT_INPUT},
            {"caption": "Every variant with that size is found", "wait": ".o-autocomplete--dropdown-item"},
            {"move": ".o-autocomplete--dropdown-menu", "hold": 2200},
            {"caption": "Mix words to narrow it down", "type": "apples gala 70", "into": PRODUCT_INPUT, "clear": True},
            {"wait": ".o-autocomplete--dropdown-item", "hold": 600},
            {"move": ".o-autocomplete--dropdown-item:first-child", "hold": 2200},
            {"click": ".o-autocomplete--dropdown-item:first-child", "hold": 1500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
