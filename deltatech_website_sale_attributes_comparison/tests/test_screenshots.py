# © 2026 Terrabit
# See README.rst file on addons root folder for license details
"""Capturile fișei consultant (RO) și ale readme/USAGE.md (EN).

Rulare, pe o bază nouă:

    odoo-bin -c odoo.conf -d <db> --without-demo=all --stop-after-init --test-enable \
        -i deltatech_website_sale_attributes_comparison,deltatech_doc_screenshots \
        --test-tags=/deltatech_website_sale_attributes_comparison:TestComparisonScreenshots
"""

import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# lista din formular: fără overflow, ca bulina evidențierii să nu fie tăiată de marginea tabelului
LIST_OVERFLOW_JS = """async () => {
    await new Promise((r) => setTimeout(r, 1500));
    document.querySelectorAll('.o_list_renderer, .o_field_x2many, .o_list_table, tbody, tr, td')
        .forEach((e) => { e.style.overflow = 'visible'; });
}"""
SCROLL_JS = """async () => {
    document.querySelector("%s").scrollIntoView({block: "center"});
    await new Promise((r) => setTimeout(r, 800));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestComparisonScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_sale_attributes_comparison"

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
        Pricelist = env["product.pricelist"].sudo()
        Pricelist.search([]).active = False
        Pricelist.create(
            {"name": "Listă standard", "currency_id": env.company.currency_id.id, "website_id": cls.website.id}
        )
        env.ref("base.user_admin").group_ids = [Command.link(env.ref("product.group_product_variant").id)]

        cls.color, colors = cls._attribute(
            ("Culoare", "Color"),
            "always",
            [("Negru", "Black", "visible"), ("Alb", "White", "visible"), ("Roșu", "Red", "hidden")],
        )
        finish, finishes = cls._attribute(
            ("Finisaj", "Finish"), "no_variant", [("Mat", "Matte", "visible"), ("Lucios", "Glossy", "hidden")]
        )
        cls.category = env["product.public.category"].create({"name": "Huse telefon"})
        cls.category.update_field_translations("name", {"ro_RO": "Huse telefon", "en_US": "Phone cases"})
        lines = [
            Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(values.ids)]})
            for attribute, values in ((cls.color, colors), (finish, finishes))
        ]
        cls.silicone, cls.leather = (
            cls._product(name_ro, name_en, price, lines)
            for name_ro, name_en, price in (
                ("Husă silicon", "Silicone case", 49.0),
                ("Husă piele", "Leather case", 89.0),
            )
        )

    @classmethod
    def _attribute(cls, names, create_variant, values):
        attribute = cls.env["product.attribute"].create(
            {"name": names[0], "create_variant": create_variant, "display_type": "pills"}
        )
        attribute.update_field_translations("name", {"ro_RO": names[0], "en_US": names[1]})
        records = cls.env["product.attribute.value"]
        for name_ro, name_en, visibility in values:
            value = records.create({"name": name_ro, "attribute_id": attribute.id, "visibility": visibility})
            value.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
            records |= value
        return attribute, records

    @classmethod
    def _product(cls, name_ro, name_en, price, lines):
        product = cls.env["product.template"].create(
            {
                "name": name_ro,
                "type": "consu",
                "list_price": price,
                "is_published": True,
                "website_id": cls.website.id,
                "public_categ_ids": [Command.set(cls.category.ids)],
                "taxes_id": [Command.clear()],
                "attribute_line_ids": lines,
            }
        )
        product.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return product

    @staticmethod
    def _path(path):
        return {"ro_RO": path, "en_US": f"/en{path}"}

    def _shots(self):
        action = self.env.ref("product.attribute_action").id
        menu = self.env.ref("website.menu_website_configuration").id
        products = (self.silicone | self.leather).mapped(lambda template: template.product_variant_ids[0])
        return [
            {
                "url": f"action={action}&menu_id={menu}&id={self.color.id}&model=product.attribute&view_type=form",
                "name": "01_valoare_ascunsa.png",
                "wait": ".o_form_view",
                "eval": LIST_OVERFLOW_JS,
                "highlight": ".o_data_row:nth-child(3) td[name='visibility']",
            },
            {
                "path": self._path(self.silicone.website_url),
                "name": "02_specificatii.png",
                "wait": "#product_specifications",
                "eval": SCROLL_JS % "#product_full_spec",
                "settle": 2500,
                "highlight": "#product_specifications table",
            },
            {
                "path": self._path(self.silicone.website_url),
                "name": "03_buton_compara.png",
                "wait": "#product_detail .o_add_compare_dyn",
                "settle": 2500,
                "highlight": "#product_detail .o_add_compare_dyn",
            },
            {
                "path": self._path("/shop/compare?products=" + ",".join(str(product.id) for product in products)),
                "name": "04_pagina_comparare.png",
                "wait": "#o_comparelist_table",
                "eval": SCROLL_JS % "ul:has(#o_comparelist_attribute)",
                "settle": 2500,
                "highlight": "ul:has(#o_comparelist_attribute)",
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True, lang="en_US")
