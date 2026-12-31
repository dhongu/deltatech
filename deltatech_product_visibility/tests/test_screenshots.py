# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Scorul de vizibilitate a produsului pe website" —
# RO pentru fișă, EN (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo
# (en/demo.gif).
#
# Seed: patru produse de mobilier de birou, câte unul pe fiecare nivel (Optim, Bun, Slab,
# Invizibil), cu imagini, descrieri, SEO și categorii completate diferit.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_product_visibility,deltatech_doc_screenshots \
#       --test-tags=/deltatech_product_visibility:TestProductVisibilityScreenshots --stop-after-init
import base64
import io
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# afișează coloanele opționale „Scor vizibilitate" și „Nivel vizibilitate" ale listei de produse
JS_SHOW_COLUMNS = """(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(1000);
    document.querySelector('.o_optional_columns_dropdown_toggle').click();
    await sleep(600);
    for (const label of ['Visibility Score', 'Visibility Level', 'Scor vizibilitate', 'Nivel vizibilitate']) {
        const item = [...document.querySelectorAll('.o-dropdown--menu .o-dropdown-item, .o-dropdown--menu label')]
            .find((e) => e.textContent.trim() === label);
        const input = item && (item.querySelector('input') || item);
        if (input && !(input.checked)) { input.click(); await sleep(600); }
    }
    document.querySelector('.o_optional_columns_dropdown_toggle').click();
    await sleep(800);
})()"""

# fila „Vizibilitate website", după numele paginii (eticheta diferă între RO și EN)
TAB_VISIBILITY = "button.nav-link[name='website_visibility']"

# bifează toate criteriile și deschide meniul ⚙ Acțiuni
JS_OPEN_ACTIONS = """(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(1000);
    document.querySelector('thead .o_list_record_selector input').click();
    await sleep(1000);
    const buttons = [...document.querySelectorAll('.o_cp_action_menus button.dropdown-toggle')];
    buttons[buttons.length - 1].click();
    await sleep(800);
})()"""


def _image(color, shape="box"):
    from PIL import Image, ImageDraw  # noqa: PLC0415

    img = Image.new("RGB", (512, 512), (245, 245, 245))
    draw = ImageDraw.Draw(img)
    if shape == "lamp":
        draw.polygon([(170, 120), (300, 120), (340, 230), (130, 230)], fill=color)
        draw.rectangle((230, 230, 250, 400), fill=(90, 90, 90))
        draw.rectangle((170, 400, 310, 425), fill=(90, 90, 90))
    elif shape == "chair":
        draw.rounded_rectangle((180, 90, 330, 260), 20, fill=color)
        draw.rectangle((160, 270, 350, 310), fill=color)
        draw.rectangle((245, 310, 265, 400), fill=(90, 90, 90))
        draw.line((180, 420, 330, 420), fill=(90, 90, 90), width=14)
    elif shape == "shelf":
        draw.rectangle((150, 80, 165, 440), fill=(90, 90, 90))
        draw.rectangle((345, 80, 360, 440), fill=(90, 90, 90))
        for y in range(100, 440, 80):
            draw.rectangle((150, y, 360, y + 14), fill=color)
    else:
        draw.rectangle((140, 180, 370, 330), fill=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductVisibilityScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_visibility"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Birotica Nord SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        for xmlid in ("sales_team.group_sale_manager", "base.group_system"):
            group = env.ref(xmlid)
            env.user.group_ids = [(4, group.id)]
            admin.group_ids = [(4, group.id)]

        Categ = env["product.public.category"]
        cls.office = Categ.create({"name": "Mobilier birou"})
        cls.lighting = Categ.create({"name": "Iluminat"})

        def product(name, vals, gallery=0):
            values = {"name": name, "type": "consu", "sale_ok": True, "company_id": company.id}
            values.update(vals)
            tmpl = env["product.template"].create(values)
            if gallery:
                env["product.image"].create(
                    [
                        {"name": f"{name} {i}", "image_1920": vals.get("image_1920"), "product_tmpl_id": tmpl.id}
                        for i in range(gallery)
                    ]
                )
            return tmpl

        seo = {
            "website_meta_title": "Lampă de birou LED reglabilă",
            "website_meta_description": "Lampă LED cu braț reglabil și trei temperaturi de culoare.",
            "website_meta_keywords": "lampă birou, LED",
        }
        cls.lamp = product(
            "Lampă de birou LED",
            dict(
                seo,
                default_code="LMP-LED",
                list_price=189,
                image_1920=_image((230, 170, 40), "lamp"),
                website_description="<p>Lampă de birou cu LED, braț reglabil, trei temperaturi de culoare.</p>",
                description_ecommerce="<p>Lumină reglabilă pentru birou.</p>",
                public_categ_ids=[(6, 0, cls.lighting.ids)],
                is_published=True,
            ),
            gallery=2,
        )
        cls.chair = product(
            "Scaun ergonomic",
            {
                "website_meta_title": "Scaun ergonomic de birou",
                "website_meta_description": "Scaun cu suport lombar și cotiere reglabile.",
                "website_meta_keywords": "scaun birou, ergonomic",
                "list_price": 749,
                "image_1920": _image((60, 110, 160), "chair"),
                "website_description": "<p>Scaun de birou cu suport lombar.</p>",
                "public_categ_ids": [(6, 0, cls.office.ids)],
                "is_published": True,
            },
        )
        cls.shelf = product(
            "Raft metalic 5 polițe",
            {
                "list_price": 320,
                "image_1920": _image((196, 69, 54), "shelf"),
                "website_description": "<p>Raft metalic cu cinci polițe reglabile, 180 x 90 cm.</p>",
                "description_ecommerce": "<p>Raft pentru arhivă și depozit.</p>",
            },
            gallery=2,
        )
        cls.cable = product("Cablu prelungitor 3 m", {"default_code": "CBL-3M", "list_price": 35})
        cls.products = cls.lamp | cls.chair | cls.shelf | cls.cable
        env.flush_all()

        cls.menu_sale = env.ref("sale.sale_menu_root")
        cls.menu_products = env.ref("sale.menu_product_template_action")
        base_action = env.ref("sale.product_template_action")
        # aceeași acțiune, limitată la datele seedate (baza are și date demo)
        cls.prod_action = base_action.copy({"domain": [("id", "in", cls.products.ids)], "path": False})
        cls.attention_action = base_action.copy(
            {
                "domain": [("id", "in", cls.products.ids)],
                "path": False,
                "context": "{'search_default_visibility_attention': 1, 'search_default_group_visibility_level': 1}",
            }
        )
        for lang in ("ro_RO", "en_US"):
            name = base_action.with_context(lang=lang).name
            (cls.prod_action | cls.attention_action).with_context(lang=lang).name = name
        cls.crit_action = env.ref("deltatech_product_visibility.visibility_criterion_action")
        cls.crit_menu = env.ref("deltatech_product_visibility.menu_visibility_criterion")

    def _form(self, product, **extra):
        shot = {
            "url": f"id={product.id}&model=product.template&view_type=form&action={self.prod_action.id}"
            f"&menu_id={self.menu_products.id}",
            "wait": ".o_form_view",
        }
        shot.update(extra)
        return shot

    def _shots(self):
        return [
            {
                "url": f"action={self.crit_action.id}&menu_id={self.crit_menu.id}&view_type=list",
                "name": "01_criterii_vizibilitate.png",
                "wait": ".o_list_view",
                "highlight": ["th[data-name='weight']", "th[data-name='active']"],
            },
            {
                "url": f"action={self.crit_action.id}&menu_id={self.crit_menu.id}&view_type=list",
                "name": "02_recalculare_scoruri.png",
                "wait": ".o_list_view",
                "eval": JS_OPEN_ACTIONS,
                "eval_wait": 1500,
                "highlight": {
                    "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Recalculează scorurile de vizibilitate')",
                    "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Recompute Visibility Scores')",
                },
            },
            self._form(self.shelf, name="03_produs_indicator.png", highlight="div[name='website_visibility_badge']"),
            self._form(
                self.shelf,
                name="04_produs_defalcare.png",
                click_btn=TAB_VISIBILITY,
                highlight=["div[name='website_visibility_score']", "div[name='website_visibility_detail']"],
            ),
            self._form(self.lamp, name="05_produs_optim.png", click_btn=TAB_VISIBILITY),
            {
                "url": f"action={self.prod_action.id}&menu_id={self.menu_products.id}&view_type=list",
                "name": "06_lista_coloane_vizibilitate.png",
                "wait": ".o_list_view",
                "eval": JS_SHOW_COLUMNS,
                "eval_wait": 1500,
                "highlight": [
                    "th[data-name='website_visibility_score']",
                    "th[data-name='website_visibility_level']",
                ],
            },
            {
                "url": f"action={self.attention_action.id}&menu_id={self.menu_products.id}&view_type=list",
                "name": "07_filtru_necesita_atentie.png",
                "wait": ".o_list_view",
                "eval": "(async () => { await new Promise((r) => setTimeout(r, 1000));"
                " document.querySelectorAll('.o_group_header').forEach((h) => h.click()); })()",
                "eval_wait": 1500,
                "highlight": ".o_searchview_facet",
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        url = (
            f"id={self.shelf.id}&model=product.template&view_type=form&action={self.prod_action.id}"
            f"&menu_id={self.menu_products.id}"
        )
        return [
            {"goto": url, "wait": "div[name='website_visibility_badge']"},
            {"caption": "Each product gets a website visibility score", "move": "div[name='website_visibility_badge']"},
            {"hold": 1500},
            {"caption": "The breakdown shows what is missing", "click": TAB_VISIBILITY},
            {"hold": 2500},
            {"caption": "The shelf has no website category yet", "click": "button.nav-link[name='website_sale']"},
            {"type": "Mobilier", "into": "div[name='public_categ_ids'] input"},
            {"wait": ".o-autocomplete--dropdown-menu", "click": ".o-autocomplete--dropdown-item:first-child"},
            {"hold": 800},
            {
                "caption": "Once added, the score moves up to Good",
                "click": TAB_VISIBILITY,
            },
            {"hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
