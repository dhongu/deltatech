# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Bara de căutare cu mai puține cereri", în RO (fișa) și
# EN (readme/USAGE.md).
#
# Seed: trei pagini publicate pe site, „Servicii de implementare / instruire / mentenanță".
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_searchbar,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_searchbar:TestSearchbarScreenshots --stop-after-init
import json
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

VIEWPORT = (1920, 700)

# deschide căutarea din antet și scrie termenul ca un vizitator
TYPE_JS = """(async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    await sleep(1500);
    const buttons = [...document.querySelectorAll('[data-bs-target="#o_search_modal"]')];
    buttons.find((button) => button.offsetParent !== null).click();
    await sleep(1000);
    const input = document.querySelector('#o_search_modal .search-query');
    input.focus();
    input.value = %s;
    input.dispatchEvent(new Event('input', {bubbles: true}));
    await sleep(3000);
})()"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSearchbarScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_searchbar"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        website = env["website"].search([("company_id", "=", company.id)], limit=1)
        langs = env["res.lang"].with_context(active_test=False).search([("code", "in", ("ro_RO", "en_US"))])
        langs.active = True
        ro = langs.filtered(lambda lang: lang.code == "ro_RO")
        website.write({"language_ids": [Command.set(langs.ids)], "default_lang_id": ro.id})
        # pagina demo „Contact Us" conține și ea cuvântul căutat, cu titlul în engleză
        env["website.page"].search([("url", "=", "/contactus")]).unlink()
        for number, name in enumerate(
            ("Servicii de implementare", "Servicii de instruire", "Servicii de mentenanță"), start=1
        ):
            env["website.page"].create(
                {
                    "name": name,
                    "url": f"/servicii-{number}",
                    "website_id": website.id,
                    "is_published": True,
                    "type": "qweb",
                    "key": f"deltatech_website_searchbar.demo_page_{number}",
                    "arch": f'<t t-call="website.layout"><div id="wrap"><h1>{name}</h1></div></t>',
                }
            )
        env.flush_all()

    def _shots(self):
        def shot(term, name, highlight):
            return {
                "path": {"ro_RO": "/", "en_US": "/en"},
                "name": name,
                "wait": "#wrapwrap",
                "eval": TYPE_JS % json.dumps(term),
                "highlight": highlight,
                "settle": 1000,
            }

        return [
            # Pasul 1 — sub 4 caractere: nicio sugestie
            shot("ser", "01_termen_scurt.png", ["#o_search_modal .search-query"]),
            # Pasul 2 — de la 4 caractere: sugestiile
            shot("servicii", "02_sugestii.png", ["#o_search_modal .search-query", "#o_search_modal .o_dropdown_menu"]),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=VIEWPORT)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=VIEWPORT, lang="en_US")
