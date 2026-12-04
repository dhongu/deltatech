# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Categorii de produse pe companie" — în RO pentru fișă și în EN
# pentru readme/USAGE.md, plus GIF-ul demo (EN) pentru pagina de Apps.
#
# Două companii: „Demo Mobilier SRL" (compania capturilor) și „Demo Distribuție SRL", fiecare cu
# categoria ei. Lista categoriilor se pozează o dată din fiecare companie (compania curentă a
# utilizatorului dă compania activă a sesiunii de browser).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_product_category,stock,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

SETTING = "#company_share_product_category_setting"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductCategoryScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_category"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        env = cls.env
        env["res.lang"]._activate_lang("en_US")
        cls.company_a = cls.prepare_ro_company(name="Demo Mobilier SRL") or env.company
        cls.company_b = env["res.company"].create(
            {"name": "Demo Distribuție SRL", "currency_id": env.ref("base.RON").id}
        )
        cls.admin = env.ref("base.user_admin")
        cls.admin.write(
            {
                "group_ids": [Command.link(env.ref("base.group_multi_company").id)],
                "company_ids": [Command.link(cls.company_a.id), Command.link(cls.company_b.id)],
                "company_id": cls.company_a.id,
            }
        )
        Category = env["product.category"]
        cls.cat_a = Category.create({"name": "Materii prime mobilier", "company_id": cls.company_a.id})
        cls.cat_b = Category.create({"name": "Mărfuri distribuție", "company_id": cls.company_b.id})
        # separă categoriile pe companii (setarea debifată activează regula multi-companie)
        env["res.config.settings"].create({"company_share_product_category": False}).set_values()
        env.flush_all()

    # ------------------------------------------------------------------
    # URL-uri
    # ------------------------------------------------------------------
    def _ref(self, xmlid):
        return self.env.ref(xmlid, raise_if_not_found=False)

    def _categories_url(self, record=None):
        action = self._ref("product.product_category_action_form")
        menu = self._ref("stock.menu_product_category_config_stock")
        url = f"action={action.id}&model=product.category&view_type={'form' if record else 'list'}"
        if menu:
            url += f"&menu_id={menu.id}"
        if record:
            url += f"&id={record.id}"
        return url

    def _new_product_url(self):
        action = self._ref("stock.product_template_action_product") or self._ref("product.product_template_action")
        return f"action={action.id}&model=product.template&view_type=form"

    def _settings_shot(self, name, highlight):
        return {
            "path": "/odoo/settings?debug=1",
            "name": name,
            "wait": SETTING,
            "timeout": 60000,
            "eval": f"document.querySelector('{SETTING}').scrollIntoView({{block: 'center'}})",
            "settle": 2000,
            "highlight": highlight,
        }

    def _shots_company_a(self):
        return [
            self._settings_shot("01_setare_partajare.png", [f"{SETTING} input", ".o_form_button_save"]),
            {
                "url": self._categories_url(self.cat_a),
                "name": "02_categorie_companie.png",
                "wait": ".o_form_view",
                "settle": 1500,
                "highlight": ["div[name='company_id']"],
            },
            {
                "url": self._categories_url(),
                "name": "03_categorii_companie_a.png",
                "wait": ".o_list_view",
                "settle": 1500,
                "highlight": [".o_switch_company_menu"],
            },
        ]

    def _shots_company_b(self):
        return [
            {
                "url": self._categories_url(),
                "name": "04_categorii_companie_b.png",
                "wait": ".o_list_view",
                "settle": 1500,
                "highlight": [".o_switch_company_menu"],
            },
        ]

    def _shots_product(self):
        return [
            {
                "url": self._new_product_url(),
                "name": "05_produs_companie_implicita.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": ["div[name='categ_id']", "div[name='company_id']"],
            },
        ]

    def _capture(self, lang):
        self.admin.company_id = self.company_a
        self.env.flush_all()
        self.capture_screenshots(self._shots_company_a(), lang=lang)
        self.admin.company_id = self.company_b
        self.env.flush_all()
        self.capture_screenshots(self._shots_company_b(), lang=lang)
        self.admin.company_id = self.company_a
        self.env.flush_all()
        self.capture_screenshots(self._shots_product(), lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    # ------------------------------------------------------------------
    # GIF demo (pagina de Apps e în engleză)
    # ------------------------------------------------------------------
    def _gif_steps(self):
        # pornim cu categoriile comune, ca GIF-ul să arate debifarea setării
        self.env["res.config.settings"].create({"company_share_product_category": True}).set_values()
        self.admin.company_id = self.company_a
        self.env.flush_all()
        return [
            {"path": "/odoo/settings?debug=1", "wait": SETTING, "timeout": 60000},
            {"eval": f"document.querySelector('{SETTING}').scrollIntoView({{block: 'center'}})", "hold": 800},
            {"caption": "Product categories are shared by default"},
            {"move": f"{SETTING} input", "hold": 1200},
            {"caption": "Unticked, each company keeps its own"},
            {"click": f"{SETTING} input", "hold": 600},
            {"click": ".o_form_button_save", "wait_after": f"{SETTING}", "hold": 1500},
            {"caption": "A category is set on one company"},
            {"goto": self._categories_url(self.cat_a), "wait": "div[name='company_id']"},
            {"move": "div[name='company_id']", "hold": 2000},
            {"caption": "The other company's categories stay hidden"},
            {"goto": self._categories_url(), "wait": ".o_list_view"},
            {"move": ".o_list_renderer", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
