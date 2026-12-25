# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Istoricul prețurilor de achiziție" — generate în RO
# (fișă) și EN (USAGE.md), plus GIF-ul demo EN.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_purchase_price_history,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPurchasePriceHistoryScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_purchase_price_history"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Construct SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [(4, company.id)], "company_id": company.id, "name": "Maria Ionescu"})
        for xmlid in ("purchase.group_purchase_manager",):
            admin.group_ids = [(4, env.ref(xmlid).id)]

        # Odoo 20: is_company e calculat (entitate comercială + CUI) — firma se marchează prin CUI
        cls.vendor = env["res.partner"].create(
            {"name": "Beta Materiale SRL", "vat": "RO18547290", "country_id": env.ref("base.ro").id}
        )
        cls.product = env["product.product"].create(
            {"name": "Ciment Portland 40 kg", "type": "consu", "purchase_ok": True, "standard_price": 25}
        )
        today = fields.Date.context_today(env["account.move"])
        # trei facturi în ultimele 12 luni și una mai veche, care nu intră în calcul
        cls.bills = env["account.move"]
        for months, qty, price in ((14, 50, 22), (2, 10, 28), (1, 20, 30), (0, 5, 32)):
            date = today - relativedelta(months=months, days=10 if not months else 0)
            cls.bills |= cls._bill(date, qty, price)
        cls.bills.action_post()
        cls.cron = env.ref("deltatech_purchase_price_history.ir_cron_product_purchase_price_history")
        env["product.template"].compute_purchase_history()
        env.flush_all()

    @classmethod
    def _bill(cls, date, qty, price):
        return cls.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": cls.vendor.id,
                "invoice_date": date,
                "date": date,
                "invoice_line_ids": [
                    Command.create({"product_id": cls.product.id, "quantity": qty, "price_unit": price})
                ],
            }
        )

    def _shots(self):
        bills_action = self.env.ref("account.action_move_in_invoice_type")
        product_action = self.env.ref("purchase.product_normal_action_puchased")
        bill = self.bills.sorted("invoice_date")[-1]
        return [
            {
                "url": f"action={bills_action.id}&model=account.move&view_type=list",
                "name": "01_facturi_furnizor.png",
                "wait": ".o_list_view",
                "settle": 2000,
            },
            {
                "url": f"action={bills_action.id}&id={bill.id}&model=account.move&view_type=form",
                "name": "02_factura_furnizor.png",
                "wait": ".o_form_view",
                "highlight": ["td[name='quantity']", "td[name='price_unit']"],
                "settle": 2000,
            },
            {
                "path": f"/odoo/action-base.ir_cron_act/{self.cron.id}?debug=1",
                "name": "03_actiune_programata.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='method_direct_trigger']"],
                "settle": 2000,
            },
            {
                "url": (
                    f"action={product_action.id}&id={self.product.product_tmpl_id.id}"
                    "&model=product.template&view_type=form"
                ),
                "name": "04_produs_preturi_achizitie.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Achiziții", "en_US": "Purchase"},
                # tabul se randează asincron: așteptăm câmpurile înainte de evidențiere
                "eval": "document.querySelector(\".o_field_widget[name='avg_purchase_price']\")?.scrollIntoView()",
                "eval_wait": 1200,
                "highlight": [
                    ".o_field_widget[name='min_purchase_price']",
                    ".o_field_widget[name='max_purchase_price']",
                    ".o_field_widget[name='avg_purchase_price']",
                ],
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        menu = self.env.ref("purchase.menu_purchase_root")
        bills_action = self.env.ref("account.action_move_in_invoice_type")
        product_action = self.env.ref("purchase.product_normal_action_puchased")
        tmpl = self.product.product_tmpl_id
        return [
            {"goto": f"action={bills_action.id}&menu_id={menu.id}&model=account.move&view_type=list"},
            {"caption": "Vendor bills hold the real purchase prices", "hold": 2000},
            {
                "goto": (
                    f"action={product_action.id}&menu_id={menu.id}&id={tmpl.id}&model=product.template&view_type=form"
                ),
                "wait": ".o_form_view",
            },
            {"caption": "A daily job reads the bills of the last 12 months"},
            {"click": "button.nav-link:has-text('Purchase')", "hold": 1500},
            {"caption": "Minimum, maximum and average price on the product"},
            {"move": "div[name='avg_purchase_price']", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")  # pagină EN -> static/description/en/demo.gif
