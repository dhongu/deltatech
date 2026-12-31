# ©  2026 Terrabit
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant „Imaginile de produs — fundal eliminat, duplicate
# șterse, spațiu recuperat" (interfața în RO) și pentru readme/USAGE.md (aceleași ecrane, în EN).
#
# Fotografiile de produs vin din `demo_photos.py`, iar modelul AI (rembg) e simulat: păstrează doar
# flaconul, ca un model real care pierde pâlnia de lângă el. Așa capturile ies la fel la fiecare
# rulare și nu au nevoie de rembg instalat.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_image_optimize,deltatech_doc_screenshots \
#       --test-tags=/deltatech_image_optimize:TestImageOptimizeScreenshots --stop-after-init
import json
import unittest
from unittest.mock import patch
from urllib.parse import quote

from odoo.tests import tagged

from odoo.addons.deltatech_image_optimize.models import image_background, ir_attachment

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase

    from . import demo_photos
except ImportError:
    ScreenshotCase = None

MENU_LABEL = {"ro_RO": "Elimină fundalul imaginii", "en_US": "Remove Image Background"}
WIZARD_VIEWPORT = (1920, 1400)
# tabla de șah pusă sub imaginea transparentă, ca în coloana „After" a asistentului
CHECKER_JS = (
    "document.querySelectorAll(%s).forEach(img => {"
    "img.style.backgroundColor = '#fff';"
    "img.style.backgroundImage = 'conic-gradient(#d0d0d0 25%%, #fff 0 50%%, #d0d0d0 0 75%%, #fff 0)';"
    "img.style.backgroundSize = '16px 16px';})"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestImageOptimizeScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_image_optimize"

    @classmethod
    def setUpClass(cls):
        # tooling-ul de capturi (deltatech_doc_screenshots) poate lipsi de pe disc
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil; capturile fișei se sar")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Catalog SRL")
        env = cls.env
        # capturile folosesc limita implicită de previzualizare (bg_sync_limit = 5 imagini)
        cls._set_param("bg_sync_limit", "5")

        cls.injector = cls._create_product(
            "AD-300-INJ",
            "Diesel injector cleaner 300ml",
            "Aditiv curățare injectoare diesel 300ml",
            demo_photos.with_funnel("diesel_additive"),
        )
        cls.oil = cls._create_product(
            "AD-300-ULE",
            "Engine oil treatment 300ml",
            "Tratament ulei motor 300ml",
            demo_photos.on_white("oil_treatment"),
        )
        cls.diesel = cls._create_product(
            "AD-1000-MOT", "Diesel additive 1L", "Aditiv motorină 1L", demo_photos.on_shelf("engine_oil")
        )
        products = cls.injector | cls.oil | cls.diesel

        # galeria: aceeași poză de două ori pe un produs (duplicat de șters) și o poză comună
        # pe două produse (raportată, dar păstrată)
        repeated = demo_photos.on_white("oil_treatment", height=900)
        shared = demo_photos.product_range(["fuel_additive", "diesel_additive", "oil_treatment"])
        cls.gallery = env["product.image"].create(
            [
                {"name": cls.oil.name, "product_tmpl_id": cls.oil.id, "image_1920": repeated},
                {"name": cls.oil.name, "product_tmpl_id": cls.oil.id, "image_1920": repeated},
                {"name": "Additives range", "product_tmpl_id": cls.injector.id, "image_1920": shared},
                {"name": "Additives range", "product_tmpl_id": cls.diesel.id, "image_1920": shared},
            ]
        )

        # lista produselor din capturi, fără produsele altor module
        cls.products_action = env["ir.actions.act_window"].create(
            {
                "name": "Products",
                "res_model": "product.template",
                "view_mode": "list,form",
                "domain": [("id", "in", products.ids)],
            }
        )
        cls.products_action.with_context(lang="ro_RO").name = "Produse"
        cls.params_action = env["ir.actions.act_window"].create(
            {
                "name": "System Parameters",
                "res_model": "ir.config_parameter",
                "view_mode": "list,form",
                "domain": [("key", "=like", "deltatech_image_optimize.bg%")],
            }
        )
        cls.params_action.with_context(lang="ro_RO").name = "Parametri de sistem"
        env.flush_all()

    @classmethod
    def _create_product(cls, code, name_en, name_ro, photo):
        product = cls.env["product.template"].create(
            {"name": name_en, "default_code": code, "image_1920": photo, "is_published": True}
        )
        product.with_context(lang="en_US").name = name_en
        product.with_context(lang="ro_RO").name = name_ro
        return product

    def _name_gallery(self, lang):
        """Numele imaginilor din galerie nu se traduc: se scriu în limba capturilor."""
        names = {"ro_RO": "Gamă aditivi", "en_US": "Additives range"}
        self.gallery[:2].name = self.oil.with_context(lang=lang).name
        self.gallery[2:].name = names[lang]
        self.env.flush_all()

    @classmethod
    def _set_param(cls, key, value):
        cls.env["ir.config_parameter"].sudo().set_param(f"deltatech_image_optimize.{key}", value)

    def _patch_rembg(self):
        """rembg „instalat", cu modelul simulat."""
        for target in (
            patch.object(ir_attachment, "_rembg_available", lambda: True),
            patch.object(image_background, "_rembg_available", lambda: True),
            patch.object(ir_attachment, "_rembg_cutout", demo_photos.fake_cutout),
        ):
            self.startPatcher(target)

    @staticmethod
    def _open_action_js(codes, label, open_wizard=True):
        """Bifează produsele, deschide meniul Acțiuni și, opțional, pornește acțiunea."""
        return f"""(async () => {{
            const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
            const codes = {json.dumps(codes)};
            const waitFor = async (test) => {{
                for (let i = 0; i < 40 && !test(); i++) {{
                    await sleep(250);
                }}
            }};
            // venind din alt ecran, lista se randează după ce selectorul de așteptare a apărut
            await waitFor(() => document.querySelectorAll('.o_data_row').length >= codes.length);
            for (const row of document.querySelectorAll('.o_data_row')) {{
                if (codes.some((n) => row.innerText.includes(n))) {{
                    row.querySelector('.o_list_record_selector input').click();
                    await sleep(200);
                }}
            }}
            await waitFor(() => document.querySelector('.o_cp_action_menus .dropdown-toggle'));
            await sleep(400);
            document.querySelector('.o_cp_action_menus .dropdown-toggle').click();
            await sleep(600);
            if ({json.dumps(open_wizard)}) {{
                [...document.querySelectorAll('.o-dropdown-item, .dropdown-item')]
                    .find((e) => e.innerText.includes({json.dumps(label)})).click();
                await waitFor(() => document.querySelector('.modal .o_form_view'));
                await sleep(800);
            }}
        }})()"""

    def _products_shot(self, name, products, open_wizard=True, action=None, **kw):
        codes = products.mapped("default_code")
        checker = ".then(() => " + CHECKER_JS % json.dumps(".o_dt_bg_checker img") + ")" if open_wizard else ""
        shot = {
            "url": f"action={(action or self.products_action).id}&view_type=list",
            "name": name,
            "wait": ".o_list_view",
            "eval": {
                lang: self._open_action_js(codes, label, open_wizard) + checker for lang, label in MENU_LABEL.items()
            },
            "eval_wait": 1500,
            "settle": 1500,
        }
        shot.update(kw)
        return shot

    def test_capture_fise(self):
        self._capture_flow("ro_RO")

    def test_capture_usage(self):
        self._capture_flow("en_US")

    def _capture_flow(self, lang):
        self._patch_rembg()
        self._name_gallery(lang)
        all_products = self.injector | self.oil | self.diesel
        # 4 imagini (2 principale + 2 din galerie): încap în limita de previzualizare
        preview_products = self.injector | self.diesel

        # Pasul 1 — acțiunea pe lista de produse; Pasul 2 — previzualizarea, metoda automată
        self.capture_screenshots(
            [
                self._products_shot(
                    "01_produse_actiune.png",
                    all_products,
                    open_wizard=False,
                    highlight={lang: f".o-dropdown-item:has-text('{label}')" for lang, label in MENU_LABEL.items()},
                ),
                self._products_shot("02_previzualizare_automat.png", preview_products, full=True),
            ],
            viewport=WIZARD_VIEWPORT,
            lang=lang,
        )

        # Pasul 3 — modelul AI pierde pâlnia: rândul e semnalat și debifat
        self._set_param("bg_method", "rembg")
        self.env.flush_all()
        self.capture_screenshots(
            [
                self._products_shot(
                    "03_avertisment_model_ai.png",
                    self.injector,
                    full=True,
                    highlight=["button[name='action_refresh']", ".modal td[name='warning']"],
                ),
            ],
            viewport=WIZARD_VIEWPORT,
            lang=lang,
        )

        # Pasul 4 — rezultatul aplicat pe produs (metoda automată)
        self._set_param("bg_method", "auto")
        action = self.injector.action_dt_remove_background()
        wizard = self.env[action["res_model"]].browse(action["res_id"])
        # doar imaginea principală: poza din galerie rămâne comună cu alt produs (Pasul 6)
        wizard.line_ids.filtered(lambda line: line.res_model == "product.image").to_apply = False
        wizard.action_apply()
        self.env.flush_all()

        dedup_action = self.env.ref("deltatech_image_optimize.action_product_image_dedup")
        cron = self.env.ref("deltatech_image_optimize.ir_cron_dt_image_optimize")
        self.capture_screenshots(
            [
                {
                    "url": f"action={self.products_action.id}&id={self.injector.id}"
                    "&model=product.template&view_type=form",
                    "name": "04_produs_dupa.png",
                    "wait": ".o_form_view",
                    # doar antetul cu imaginea; tab-urile produsului (prețuri, taxe) nu țin de pas
                    "eval": CHECKER_JS % json.dumps("div[name='image_1920'] img")
                    + "; document.querySelector('.o_form_sheet .o_notebook')?.remove()",
                    "highlight": ["div[name='image_1920']"],
                    "settle": 2000,
                },
                # Pasul 5 — toate cele 3 produse: 7 imagini, peste limită, deci coada
                self._products_shot(
                    "05_coada.png", all_products, highlight=[".modal footer button[name='action_apply']"]
                ),
                {
                    "url": f"action={self.params_action.id}&view_type=list",
                    "name": "06_parametri_sistem.png",
                    "wait": ".o_list_view",
                },
                {
                    "url": f"action={self.env.ref('deltatech_image_optimize.action_product_image_duplicate').id}"
                    "&view_type=list",
                    "name": "07_imagini_duplicate.png",
                    "wait": ".o_list_view",
                    # fără filtrul implicit „Removable", ca să se vadă și poza comună mai multor produse
                    "eval": "document.querySelector('.o_searchview_facet .o_facet_remove')?.click()",
                    "eval_wait": 1500,
                    "highlight": ["td[name='removable_count']"],
                },
                {
                    "url": f"action={dedup_action.id}",
                    "name": "08_eliminare_duplicate.png",
                    "wait": ".modal .o_form_view",
                    "highlight": ["button[name='action_apply']"],
                    "settle": 2000,
                },
                {
                    "url": f"id={cron.id}&model=ir.cron&view_type=form",
                    "name": "09_recomprimare_cron.png",
                    "wait": ".o_form_view",
                    "highlight": ["button[name='method_direct_trigger']", "div[name='active']"],
                },
            ],
            viewport=WIZARD_VIEWPORT,
            lang=lang,
        )

    # JS: după selectarea pozei în editor, pornește „Remove Background" și așteaptă previzualizarea
    EDITOR_JS = """(async () => {
        const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
        const waitFor = async (test) => {
            for (let i = 0; i < 80 && !test(); i++) {
                await sleep(250);
            }
            return test();
        };
        document.querySelector(".o_customize_tab button[data-action-id='dtRemoveImageBackground']").click();
        await waitFor(() => document.querySelector('.o_dt_bg_dialog img.o_dt_bg_after'));
        await sleep(600);
    })()"""

    def test_capture_fise_noutati(self):
        self._capture_news("ro_RO")

    def test_capture_usage_news(self):
        self._capture_news("en_US")

    def _capture_news(self, lang):
        self._name_gallery(lang)
        # Pasul 6 — Frame only: fundalul rămâne, produsul e încadrat într-un pătrat
        framed = self._create_product(
            "AD-250-BEN", "Petrol additive 250ml", "Aditiv benzină 250ml", demo_photos.wide_with_logo("fuel_additive")
        )
        framed_action = self.env["ir.actions.act_window"].create(
            {
                "name": "Products",
                "res_model": "product.template",
                "view_mode": "list,form",
                "domain": [("id", "=", framed.id)],
            }
        )
        framed_action.with_context(lang="ro_RO").name = "Produse"
        self._set_param("bg_method", "frame")
        self.env.flush_all()
        self.capture_screenshots(
            [
                self._products_shot(
                    "10_previzualizare_incadrare.png",
                    framed,
                    action=framed_action,
                    full=True,
                    highlight=[
                        ".modal div[name='method']",
                        ".modal div[name='margin']",
                        ".modal div[name='frame_min_island']",
                        ".modal div[name='color']",
                    ],
                ),
            ],
            viewport=WIZARD_VIEWPORT,
            lang=lang,
        )

        # Pasul 7 — butonul „Remove Background" din editorul de website
        self._set_param("bg_method", "auto")
        self.align_website_company()
        # editorul se deschide doar pe limba implicită a site-ului; în alta pornește traducerea
        language = self.env["res.lang"].search([("code", "=", lang)], limit=1)
        self.env["website"].search([]).write({"language_ids": [(4, language.id)], "default_lang_id": language.id})
        self.env.flush_all()
        path = quote(self.oil.website_url, safe="")
        self.capture_screenshots(
            [
                {
                    "path": f"/odoo/action-website.website_preview?path={path}&enable_editor=1",
                    "name": "11_editor_eliminare_fundal.png",
                    "wait": ".o_builder_sidebar_open .o-snippets-tabs",
                    "timeout": 90000,
                    # click real în iframe: editorul selectează poza la evenimentele browserului
                    "click_btn": "iframe >> internal:control=enter-frame >> "
                    "#o-carousel-product .o_product_detail_img_wrapper img",
                    "wait_after": ".o_customize_tab button[data-action-id='dtRemoveImageBackground']",
                    "eval": self.EDITOR_JS + ".then(() => " + CHECKER_JS % json.dumps(".o_dt_bg_checker img") + ")",
                    "eval_wait": 1500,
                    "highlight": [
                        ".o_customize_tab button[data-action-id='dtRemoveImageBackground']",
                        ".modal .o_dt_bg_dialog > div:first-child",
                        ".modal .o_dt_bg_apply",
                    ],
                    "settle": 2000,
                },
            ],
            viewport=(1920, 1080),
            lang=lang,
        )
