# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Rețete cu concentrație” (RO, pentru fișă).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_mrp_concentration,deltatech_doc_screenshots \
#       --test-tags=/deltatech_mrp_concentration:TestConcentrationScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


SHOW_UOM_JS = """async () => {
    const toggle = document.querySelector(".o_optional_columns_dropdown_toggle, .o_optional_columns_dropdown button");
    if (!toggle) { return; }
    toggle.click();
    await new Promise((r) => setTimeout(r, 500));
    for (const label of document.querySelectorAll(".o-dropdown--menu .dropdown-item, .o_optional_columns_dropdown .dropdown-item")) {
        if (/UdM|UoM|Unitate/i.test(label.textContent)) {
            const box = label.querySelector("input[type=checkbox]");
            if (box && !box.checked) { box.click(); }
        }
    }
    await new Promise((r) => setTimeout(r, 500));
    document.body.click();
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestConcentrationScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_mrp_concentration"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.company = cls.prepare_ro_company()
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.group_ids = [Command.link(env.ref("mrp.group_mrp_byproducts").id)]
        kg = env.ref("uom.product_uom_kgm")
        gram = env.ref("uom.product_uom_gram")
        Product = env["product.product"]

        def product(name):
            return Product.create({"name": name, "type": "consu", "uom_id": kg.id, "is_storable": True})

        cls.diluant = product("Apă demineralizată")
        cls.active = product("Acid clorhidric 50%")

        def bom(name, concentration, lines, byproduct=None):
            final = product(name)
            vals = {
                "product_tmpl_id": final.product_tmpl_id.id,
                "product_uom_id": kg.id,
                "product_qty": 100.0,
                "type": "normal",
                "concentration": concentration,
                "concentration_primary": 50.0,
                "bom_line_ids": [
                    Command.create(
                        {
                            "product_id": cls.active.id,
                            "product_qty": 1.0,
                            "product_uom_id": lines,
                            "ingredient_type": "primary",
                        }
                    ),
                    Command.create(
                        {
                            "product_id": cls.diluant.id,
                            "product_qty": 1.0,
                            "product_uom_id": lines,
                            "ingredient_type": "secondary",
                        }
                    ),
                ],
            }
            if byproduct:
                vals["byproduct_ids"] = [
                    Command.create({"product_id": byproduct.id, "product_qty": 0.0, "product_uom_id": kg.id})
                ]
            record = env["mrp.bom"].create(vals)
            record._onchange_concentration_primary()
            return final, record

        cls.final_kg, cls.bom_kg = bom("Soluție HCl 20% (kg)", 20.0, kg.id)
        cls.final_g, cls.bom_g = bom("Soluție HCl 20% (g)", 20.0, gram.id)
        cls.final_conc, cls.bom_conc = bom("Soluție HCl 60%", 60.0, kg.id, byproduct=product("Condens recuperat"))
        cls.mo = env["mrp.production"].create(
            {"product_id": cls.final_kg.id, "bom_id": cls.bom_kg.id, "product_qty": 100.0, "product_uom_id": kg.id}
        )
        cls.mo.concentration = 20.0
        cls.mo.concentration_primary = 50.0
        cls.mo._onchange_concentration_primary()

    def _bom_url(self, bom):
        return f"id={bom.id}&model=mrp.bom&view_type=form"

    def _shots(self):
        fields_hl = ["div[name='concentration']", "div[name='concentration_primary']"]
        return [
            {
                "url": self._bom_url(self.bom_kg),
                "name": "01_reteta_concentratii.png",
                "wait": ".o_form_view",
                "highlight": fields_hl,
                "settle": 2500,
            },
            {
                "url": self._bom_url(self.bom_g),
                "name": "02_unitati_masura.png",
                "wait": ".o_form_view",
                # coloana UoM e opțională pe liniile rețetei: o afișăm din selectorul de coloane
                "eval": SHOW_UOM_JS,
                "highlight": fields_hl,
                "settle": 2500,
            },
            {
                "url": self._bom_url(self.bom_conc),
                "name": "03_concentrare_subprodus.png",
                "wait": ".o_form_view",
                "highlight": fields_hl,
                "click_tab": "Produse secundare",
                "settle": 2500,
            },
            {
                "url": f"id={self.mo.id}&model=mrp.production&view_type=form",
                "name": "04_ordin_productie.png",
                "wait": ".o_form_view",
                "highlight": fields_hl,
                "settle": 2500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())
