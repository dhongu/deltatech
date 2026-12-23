# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Adaos comercial pe produs” — generate în timpul testelor, pe
# compania „Demo Comerț SRL” în RON: în RO pentru fișă și în EN (static/description/en/) pentru
# readme/USAGE.md.
#
# Seedează un produs cu prețul de vânzare, costul și adaosul comercial completate; adaosul se
# modifică o dată (20 → 25), ca istoricul din jurnalul produsului să aibă o înregistrare.
#
# Rulare:
#   /opt/odoo-venv/bin/python /opt/odoo/odoo-bin -c /etc/odoo19.conf -d <db> \
#       -i deltatech_product_trade_markup,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_product_trade_markup:TestTradeMarkupScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

TRADE_MARKUP_FIELD = "div[name='trade_markup']"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestTradeMarkupScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_product_trade_markup"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Comerț SRL")
        company = cls.env.company
        cls.env.ref("base.user_admin").write({"company_ids": [Command.link(company.id)], "company_id": company.id})

        # AccountTestInvoicingCommon oprește urmărirea modificărilor; o repornim pentru jurnal
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=False, mail_notrack=False))
        # câte un produs pe limbă: Odoo 20 formatează valoarea urmărită la scriere, în limba activă
        cls.products = {lang: cls._seed_product(lang) for lang in ("ro_RO", "en_US")}

    @classmethod
    def _seed_product(cls, lang):
        env = cls.env(context=dict(cls.env.context, lang=lang))
        product = env["product.template"].create(
            {
                "name": "Laptop business 14 inch",
                "type": "consu",
                "list_price": 4500.0,
                "standard_price": 3600.0,
                "trade_markup": 20.0,
                "company_id": env.company.id,
            }
        )
        # urmărirea modificărilor se scrie la commit; o forțăm aici ca jurnalul produsului să aibă
        # înregistrarea „20,00 → 25,00”
        env.flush_all()
        env.cr.precommit.run()
        # modificarea o face administratorul, cel care apare ca autor în jurnal
        product.with_user(env.ref("base.user_admin")).trade_markup = 25.0
        env.flush_all()
        env.cr.precommit.run()
        return product

    def _url(self):
        return {
            lang: f"id={product.id}&model=product.template&view_type=form" for lang, product in self.products.items()
        }

    def _shots(self):
        return [
            # 1. Formularul produsului, tab-ul „Informații generale”, cu câmpul „Adaos comercial”
            {
                "url": self._url(),
                "name": "01_produs_adaos_comercial.png",
                "wait": ".o_form_view",
                "highlight": [TRADE_MARKUP_FIELD, "div[name='list_price']", "div[name='standard_price']"],
                "settle": 2000,
            },
            # 2. Jurnalul produsului: modificarea adaosului comercial, cu valoarea veche și cea nouă
            {
                "url": self._url(),
                "name": "02_istoric_adaos_comercial.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [".o-mail-Message", TRADE_MARKUP_FIELD],
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
