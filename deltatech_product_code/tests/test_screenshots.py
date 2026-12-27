# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Codificarea automată a produselor" — generate în timpul
# testelor, în limba RO, pe compania „RO Company" în RON.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_product_code,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


# formularul unui produs nou: numele și categoria completate ca de operator
FILL_NEW_PRODUCT = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let t = 0; t < 15000 && !document.querySelector("div[name='name'] :is(input, textarea)"); t += 200) {
        await sleep(200);
    }
    await sleep(800);
    const name = document.querySelector("div[name='name'] :is(input, textarea)");
    name.focus();
    name.value = 'Filtru de ulei';
    name.dispatchEvent(new Event('input', {bubbles: true}));
    name.dispatchEvent(new Event('change', {bubbles: true}));
    const categ = document.querySelector("div[name='categ_id'] input");
    categ.focus();
    categ.value = 'Piese de schimb';
    categ.dispatchEvent(new Event('input', {bubbles: true}));
    for (let t = 0; t < 10000 && !document.querySelector('.o-autocomplete--dropdown-item'); t += 200) {
        await sleep(200);
    }
    const item = document.querySelector('.o-autocomplete--dropdown-item a, .o-autocomplete--dropdown-item');
    if (item) { item.click(); }
    await sleep(800);
}"""


# fila Atribute și variante deschisă: butonul de recalculare deschide previzualizarea
OPEN_WIZARD = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const selector = "button[name='action_recalculate_variant_reference']";
    for (let t = 0; t < 10000 && !document.querySelector(selector); t += 200) {
        await sleep(200);
    }
    document.querySelector(selector).click();
    for (let t = 0; t < 10000 && !document.querySelector('.modal .o_data_row'); t += 200) {
        await sleep(200);
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductCodeScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_code"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        # planul de conturi și taxele RO, ca pe ecrane să apară conturile OMFP și TVA 21%
        if env.company.chart_template != "ro":
            env["account.chart.template"].try_loading("ro", company=env.company, install_demo=False)
        sequence = env["ir.sequence"].create(
            {"name": "Coduri produse", "code": "product.code.shots", "prefix": "ZZ", "padding": 4}
        )
        cls.category = env["product.category"].create(
            {
                "name": "Piese de schimb",
                "sequence_id": sequence.id,
                "generate_barcode": True,
                "barcode_source": "internal",
                "prefix_barcode": "20",
                "barcode_random": False,
            }
        )
        # produsul de la pașii 3 și 4: codurile generate la creare
        cls.coded_product = env["product.template"].create({"name": "Filtru de aer", "categ_id": cls.category.id})
        cls.product_action = env.ref("product.product_template_action")
        # pașii 5-7: referința variantei din rădăcină și codurile valorilor de atribut
        # fila „Atribute și variante” apare doar cu variantele activate
        env.ref("base.user_admin").group_ids += env.ref("product.group_product_variant")
        cls.color = env["product.attribute"].create(
            {
                "name": "Culoare",
                "sequence": 1,
                "use_in_reference": True,
                "value_ids": [
                    Command.create({"name": "Roșu", "reference_code": "R"}),
                    Command.create({"name": "Albastru", "reference_code": "AL"}),
                ],
            }
        )
        size = env["product.attribute"].create(
            {
                "name": "Mărime",
                "sequence": 2,
                "use_in_reference": True,
                "value_ids": [
                    Command.create({"name": "S", "reference_code": "S"}),
                    Command.create({"name": "M", "reference_code": "M"}),
                ],
            }
        )
        cls.shirt = env["product.template"].create(
            {
                "name": "Tricou de lucru",
                "reference_root": "TL100",
                "attribute_line_ids": [
                    Command.create({"attribute_id": a.id, "value_ids": [Command.set(a.value_ids.ids)]})
                    for a in cls.color + size
                ],
            }
        )
        # codul schimbat după crearea variantelor: referințele rămân, apar în previzualizare
        cls.color.value_ids.filtered(lambda v: v.name == "Roșu").reference_code = "RO"
        env.flush_all()
        env.invalidate_all()

    def _shots(self):
        product_form = "model=product.template&view_type=form&id="
        variants_tab = ".o_notebook a[name='variants']"
        return [
            # 1. Categoria cu secvența și opțiunile de cod de bare
            {
                "url": f"id={self.category.id}&model=product.category&view_type=form",
                "name": "01_categorie.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": ["div[name='sequence_id']", "div[name='generate_barcode']", "div[name='barcode_source']"],
            },
            # 2. Produs nou, nesalvat: categoria aleasă, referința și codul de bare goale
            {
                "url": "model=product.template&view_type=form&action=" + str(self.product_action.id),
                "eval": FILL_NEW_PRODUCT,
                "name": "02_produs_nou.png",
                "wait": ".o_form_view",
                "eval_wait": 1500,
                "settle": 2500,
                "highlight": ["div[name='categ_id']", "div[name='default_code']", "div[name='barcode']"],
            },
            # 3. Produs salvat: codurile generate
            {
                "url": product_form + str(self.coded_product.id),
                "name": "03_cod_generat.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["div[name='default_code']", "div[name='barcode']"],
            },
            # 4. Meniul Acțiuni
            {
                "url": product_form + str(self.coded_product.id),
                "name": "04_actiuni_produs.png",
                "wait": ".o_form_view",
                "click_btn": ".o_cp_action_menus button",
                "settle": 2500,
            },
            # 5. Atributul cu coduri pe valori
            {
                "url": f"id={self.color.id}&model=product.attribute&view_type=form",
                "name": "05_atribut_coduri.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["div[name='use_in_reference']", "div[name='value_ids']"],
            },
            # 6. Fila Atribute și variante: rădăcina referinței
            {
                "url": product_form + str(self.shirt.id),
                "click_btn": variants_tab,
                "name": "06_radacina_produs.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["div[name='reference_root']", "button[name='action_recalculate_variant_reference']"],
            },
            # 8. Separatorul, pe formularul companiei
            {
                "url": f"id={self.env.company.id}&model=res.company&view_type=form",
                "name": "08_separator_companie.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["div[name='variant_code_separator']"],
            },
            # 7. Previzualizarea recalculării, după schimbarea unui cod
            {
                "url": product_form + str(self.shirt.id),
                "click_btn": variants_tab,
                "eval": OPEN_WIZARD,
                "name": "07_recalculare.png",
                "wait": ".o_form_view",
                "eval_wait": 2000,
                "settle": 2500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")
