# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Catalog de produse" — RO pentru fișă,
# EN (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (en/demo.gif).
#
# Seed: categoria eCommerce „Bucătărie" cu subcategoria „Servire ceai", cinci produse cu
# imagine, referință internă și coduri alternative (unul ascuns, unul fără referință, unul
# nepublicat).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_product_catalog,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import base64
import io
import json
import unittest
from urllib.parse import quote

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# bifează rândurile listei (toate sau doar primul), apoi deschide meniul Tipărire
JS_OPEN_PRINT_TPL = """(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(1500);
    document.querySelector('SELECTOR').click();
    await sleep(1200);
    document.querySelector('.o_cp_action_menus button.dropdown-toggle').click();
    await sleep(800);
})()"""
JS_OPEN_PRINT = JS_OPEN_PRINT_TPL.replace("SELECTOR", "thead .o_list_record_selector input")
JS_OPEN_PRINT_FIRST = JS_OPEN_PRINT_TPL.replace("SELECTOR", "tbody .o_data_row .o_list_record_selector input")

PRINT_ITEM = {
    "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Catalog produse')",
    "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Product Catalog')",
}


def _image(color, shape):
    """Imagine de produs simplă, deterministă (fond colorat + o formă)"""
    from PIL import Image, ImageDraw  # noqa: PLC0415

    img = Image.new("RGB", (512, 512), (245, 245, 245))
    draw = ImageDraw.Draw(img)
    if shape == "mug":
        draw.rounded_rectangle((140, 150, 340, 400), 30, fill=color)
        draw.ellipse((310, 210, 420, 330), outline=color, width=26)
    elif shape == "bottle":
        draw.rounded_rectangle((200, 90, 310, 430), 40, fill=color)
        draw.rectangle((225, 60, 285, 100), fill=(90, 90, 90))
    elif shape == "glass":
        for x in (110, 220, 330):
            draw.polygon([(x, 170), (x + 80, 170), (x + 70, 380), (x + 10, 380)], fill=color)
    elif shape == "teapot":
        draw.ellipse((130, 170, 380, 410), fill=color)
        draw.line((370, 260, 450, 200), fill=color, width=26)
        draw.rectangle((230, 140, 280, 175), fill=(90, 90, 90))
    else:
        draw.rectangle((120, 200, 400, 360), fill=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _logo():
    """Siglă fictivă pentru antetul catalogului"""
    from PIL import Image, ImageDraw  # noqa: PLC0415

    img = Image.new("RGBA", (220, 70), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((0, 5, 60, 65), 12, fill=(196, 69, 54))
    draw.polygon([(13, 38), (30, 18), (47, 38)], fill=(255, 255, 255))
    draw.rectangle((20, 38, 40, 55), fill=(255, 255, 255))
    for i, x in enumerate(range(75, 215, 24)):
        draw.rectangle((x, 26, x + 16, 44), fill=(196, 69, 54) if i % 2 else (90, 90, 90))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductCatalogScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_catalog"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Casa Bună SRL")
        company.logo = _logo()
        env = cls.env
        Categ = env["product.public.category"]
        cls.kitchen = Categ.create({"name": "Bucătărie"})
        cls.tea = Categ.create({"name": "Servire ceai", "parent_id": cls.kitchen.id})
        cls.garden = Categ.create({"name": "Grădină"})

        def product(name, code, categ, color, shape, alts=(), published=True):
            return env["product.template"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "list_price": 50,
                    "company_id": company.id,
                    "public_categ_ids": [(6, 0, categ.ids)],
                    "image_1920": _image(color, shape),
                    "is_published": published,
                    "alternative_ids": [(0, 0, {"name": alt, "hide": hide}) for alt, hide in alts],
                }
            )

        cls.mug = product(
            "Cană ceramică 350 ml",
            "CAN-350",
            cls.kitchen,
            (196, 69, 54),
            "mug",
            [("MUG-350", False), ("ZX-0001", True)],
        )
        cls.thermos = product(
            "Termos inox 0,5 l", "TRM-050", cls.kitchen, (70, 110, 150), "bottle", [("TH500", False), ("VAC-05", False)]
        )
        cls.glasses = product("Set 6 pahare apă", False, cls.kitchen, (95, 160, 140), "glass")
        cls.teapot = product(
            "Ceainic sticlă 1 l", "CEA-100", cls.tea, (210, 150, 60), "teapot", [("TEA-1L", False)], published=False
        )
        cls.hose = product("Furtun grădină 20 m", "FUR-020", cls.garden, (60, 140, 70), "other")
        cls.products = cls.mug | cls.thermos | cls.glasses | cls.teapot
        env.flush_all()

        # acțiuni cu același nume ca cele standard, limitate la datele seedate (baza are și date demo)
        prod_action = env.ref("website_sale.product_template_action_website")
        cls.prod_action = prod_action.copy(
            {
                "domain": [("id", "in", (cls.products | cls.hose).ids)],
                "name": prod_action.name,
                "path": False,
                "context": "{'list_view_ref': 'website_sale.product_template_view_tree_website_sale'}",
            }
        )
        categ_action = env.ref("website_sale.product_public_category_action")
        cls.categ_action = categ_action.copy(
            {
                "domain": [("id", "in", (cls.kitchen | cls.tea | cls.garden).ids)],
                "name": categ_action.name,
                "path": False,
            }
        )
        for lang in ("ro_RO", "en_US"):
            cls.prod_action.with_context(lang=lang).name = prod_action.with_context(lang=lang).name
            cls.categ_action.with_context(lang=lang).name = categ_action.with_context(lang=lang).name
        cls.menu_products = env.ref("website_sale.menu_catalog_products")
        cls.menu_categ = env.ref("website_sale.menu_catalog_categories")

    def _list(self, action, menu, model):
        return f"action={action.id}&menu_id={menu.id}&model={model}&view_type=list"

    def _shots(self):
        """Ecranele din interfață (viewport lat) și rapoartele (lățime de pagină A4)"""
        product_ids = ",".join(str(i) for i in (self.products | self.hose).ids)
        return [
            {
                "url": f"id={self.mug.id}&model=product.template&view_type=form&action={self.prod_action.id}"
                f"&menu_id={self.menu_products.id}",
                "name": "01_produs_coduri_alternative.png",
                "wait": ".o_form_view",
                "click_tab": "Alternative",
                "highlight": ["div[name='alternative_ids']"],
            },
            {
                "url": self._list(self.prod_action, self.menu_products, "product.template"),
                "name": "02_produse_tiparire_catalog.png",
                "wait": ".o_list_view",
                "eval": JS_OPEN_PRINT,
                "eval_wait": 1500,
                "highlight": PRINT_ITEM,
            },
            self.report_shot("deltatech_product_catalog.report_product_catalog", product_ids, "03_catalog_produse.png"),
            {
                "url": self._list(self.categ_action, self.menu_categ, "product.public.category"),
                "name": "04_categorii_tiparire_catalog.png",
                "wait": ".o_list_view",
                "eval": JS_OPEN_PRINT_FIRST,
                "eval_wait": 1500,
                "highlight": PRINT_ITEM,
            },
            self.report_shot(
                "deltatech_product_catalog.report_category_catalog", self.kitchen, "05_catalog_categorie.png"
            ),
        ]

    def _capture(self, lang="ro_RO"):
        shots = self._shots()
        ui = [s for s in shots if "report_path" not in s]
        reports = [s for s in shots if "report_path" in s]
        self.capture_screenshots(ui, hide_systray=True, lang=lang)
        # raportul la lățimea unei pagini A4, ca în PDF: pe un ecran lat cardurile cresc și
        # imaginea acoperă textul de sub ea
        self.capture_screenshots(reports, viewport=(900, 1200), lang=lang)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        product_ids = ",".join(str(i) for i in (self.products | self.hose).ids)
        context = quote(json.dumps({"lang": "en_US", "allowed_company_ids": [self.env.company.id]}))
        return [
            {"goto": self._list(self.prod_action, self.menu_products, "product.template"), "wait": ".o_data_row"},
            {"caption": "Sales needs a printed catalog of these products", "hold": 1200},
            {"click": "thead .o_list_record_selector input", "wait_after": ".o_cp_action_menus", "hold": 800},
            {"caption": "Select them and open the Print menu"},
            {"click": ".o_cp_action_menus button.dropdown-toggle", "wait_after": ".o-dropdown--menu", "hold": 600},
            {"move": PRINT_ITEM["en_US"], "hold": 1200},
            {
                "path": f"/report/html/deltatech_product_catalog.report_product_catalog/{product_ids}?context={context}",
                "wait": "body",
                # lățimea unei pagini A4, ca în PDF
                "eval": "document.body.style.maxWidth = '860px'; document.body.style.margin = '0 auto'",
                "caption": "One card per product: image, code, name, other codes",
                "hold": 3500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(
            self._gif_steps(),
            lang="en_US",
            intro={
                "title": "Product Catalog",
                "summary": "Print a product catalog from products or eCommerce categories",
                "features": ["Catalog by product or category", "Image, codes and name per item", "Ready for print"],
            },
        )
