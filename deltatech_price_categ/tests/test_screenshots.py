# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Prețuri pe trepte" — generate în timpul testelor, în limba RO,
# pe compania „RO Company" (sumele apar în moneda companiei de test).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_price_categ,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPriceCategScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_price_categ"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.company_a = cls.prepare_ro_company()
        env = cls.env
        # planul de conturi RO dă TVA-ul românesc pe produse (altfel apar taxele planului generic)
        if "ro" in env["account.chart.template"]._get_chart_template_mapping():
            env["account.chart.template"].try_loading("ro", company=cls.company_a, install_demo=False)
        cls.company_b = env["res.company"].create(
            {"name": "Filiala Cluj SRL", "currency_id": cls.company_a.currency_id.id}
        )
        env.user.company_ids |= cls.company_b
        # regula listei de prețuri arată modul de calcul doar cu „Liste de prețuri" active; browserul intră ca admin
        (env.user | env.ref("base.user_admin")).group_ids |= env.ref("product.group_product_pricelist")
        product_model = env["product.template"].with_company(cls.company_a)
        cls.product = product_model.create(
            {
                "name": "Vopsea lavabilă 15 L",
                "list_price": 500,
                "list_price_base": "standard_price",
                "percent_copper": 0.30,
                "percent_bronze": 0.20,
                "percent_silver": 0.10,
                "percent_gold": 0.05,
                "company_id": False,
            }
        )
        cls.product.with_company(cls.company_a).standard_price = 100
        cls.product.with_company(cls.company_b).standard_price = 200
        cls.issue = product_model.create(
            {
                "name": "Rolă pentru vopsit",
                "list_price": 100,
                "list_price_base": "standard_price",
                "percent_copper": 0.30,
                "percent_bronze": 0.20,
                "percent_silver": 0.10,
                "percent_gold": 0.05,
                "company_id": False,
            }
        )
        cls.issue.with_company(cls.company_a).standard_price = 90
        cls.pricelist = env.ref("deltatech_price_categ.list_price_bronze")
        cls.pricelist.currency_id = cls.company_a.currency_id
        env["product.pricelist.item"].create(
            {
                "pricelist_id": cls.pricelist.id,
                "applied_on": "3_global",
                "compute_price": "markup",
                "base": "list_price_bronze",
            }
        )

    def _form(self, record, name, highlight, **extra):
        shot = {
            "url": f"id={record.id}&model={record._name}&view_type=form",
            "name": name,
            "wait": ".o_form_view",
            "highlight": highlight,
            "settle": 2000,
            "eval": "() => document.querySelector(\"div[name='list_price_base']\").scrollIntoView({block: 'center'})",
        }
        shot.update(extra)
        return shot

    def _shots(self):
        return [
            self._form(self.product, "01_baza_de_pret.png", ["div[name='list_price_base']"]),
            self._form(
                self.product,
                "02_procente.png",
                [
                    "div[name='percent_copper']",
                    "div[name='percent_bronze']",
                    "div[name='percent_silver']",
                    "div[name='percent_gold']",
                ],
            ),
            self._form(
                self.product,
                "03_preturi_calculate.png",
                [
                    "div[name='list_price_copper']",
                    "div[name='list_price_bronze']",
                    "div[name='list_price_silver']",
                    "div[name='list_price_gold']",
                ],
            ),
            self._form(
                self.issue,
                "04_avertisment_pret.png",
                [".alert-warning"],
                eval="() => window.scrollTo(0, 0)",
            ),
            {
                "url": f"id={self.pricelist.id}&model=product.pricelist&view_type=form",
                "name": "05_regula_lista_de_preturi.png",
                "wait": ".o_form_view",
                "click_btn": ".o_data_row td[name='price']",
                "wait_after": ".modal .o_form_view",
                "highlight": [".modal div[name='compute_price']", ".modal div[name='base']"],
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())
        # aceeași fișă de produs, văzută din filiala cu costul 200. Sesiunea browserului pornește
        # mereu în compania implicită, deci filiala preia numele și costul din compania B
        self.company_b.name = "Filiala Cluj (altă companie)"
        self.company_a.name = "Filiala Cluj SRL"
        self.product.with_company(self.company_a).standard_price = 200
        self.env.flush_all()
        shot = self._form(
            self.product,
            "06_alta_companie.png",
            [
                "div[name='standard_price']",
                "div[name='list_price_copper']",
                "div[name='list_price_bronze']",
                "div[name='list_price_silver']",
                "div[name='list_price_gold']",
            ],
        )
        self.capture_screenshots([shot])
