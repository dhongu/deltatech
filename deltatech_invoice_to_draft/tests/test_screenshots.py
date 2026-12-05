# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Readucerea în ciornă a notelor contabile" — generate în RO
# (fișă) și EN (USAGE.md), plus GIF-ul demo EN.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_invoice_to_draft,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import Command, fields
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestInvoiceToDraftScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_invoice_to_draft"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Contab SRL")
        env = cls.env
        company = env.company
        group_reset = env.ref("deltatech_invoice_to_draft.group_reset_to_draft_account_move")
        cls.admin = env.ref("base.user_admin")
        cls.admin.write(
            {
                "company_ids": [(4, company.id)],
                "company_id": company.id,
                "name": "Maria Ionescu",
                "group_ids": [(4, group_reset.id)],
            }
        )
        env.user.group_ids = [(4, group_reset.id)]
        # operator de facturare fără dreptul de readucere în ciornă
        cls.operator = new_test_user(
            env,
            login="operator",
            name="Ion Popescu",
            groups="account.group_account_invoice",
            company_id=company.id,
            company_ids=[(6, 0, company.ids)],
        )

        # Odoo 20: is_company e calculat (entitate comercială + CUI) — firma se marchează prin CUI
        cls.client = env["res.partner"].create(
            {"name": "Alfa Distribuție SRL", "vat": "RO18547290", "country_id": env.ref("base.ro").id}
        )
        product = env["product.product"]
        cls.paint = product.create({"name": "Vopsea lavabilă 15 L", "list_price": 120})
        cls.brush = product.create({"name": "Pensulă plată 50 mm", "list_price": 10})
        today = fields.Date.context_today(env["account.move"])
        cls.inv_view = cls._invoice([(cls.paint, 5, 120), (cls.brush, 20, 10)], today)
        cls.inv_draft = cls._invoice([(cls.paint, 2, 120)], today)
        cls.inv_cancel = cls._invoice([(cls.brush, 10, 10)], today)
        (cls.inv_view | cls.inv_draft | cls.inv_cancel).action_post()
        env.flush_all()

    @classmethod
    def _invoice(cls, lines, date):
        return cls.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.client.id,
                "invoice_date": date,
                "invoice_line_ids": [
                    Command.create({"product_id": product.id, "quantity": qty, "price_unit": price})
                    for product, qty, price in lines
                ],
            }
        )

    def _invoice_url(self, move):
        action = self.env.ref("account.action_move_out_invoice_type")
        return f"action={action.id}&id={move.id}&model=account.move&view_type=form"

    def _shots_admin_user(self):
        # câmpul generat de widgetul drepturilor pentru grupurile fără privilegiu (Extra drepturi)
        group = self.env.ref("deltatech_invoice_to_draft.group_reset_to_draft_account_move")
        field = f"field_group_{group.id}"
        return [
            {
                "path": f"/odoo/action-base.action_res_users/{self.admin.id}?debug=1",
                "name": "01_drept_utilizator.png",
                "wait": ".o_form_view",
                "click_tab": "Access Rights",
                "eval": f"document.querySelector(\"div[name='{field}']\").scrollIntoView({{block: 'center'}})",
                "highlight": [f"div[name='{field}']"],
                "settle": 2000,
            },
        ]

    def _shots_operator(self):
        return [
            {
                "url": self._invoice_url(self.inv_view),
                "name": "02_factura_fara_drept.png",
                "wait": ".o_form_view",
                "settle": 2000,
            },
        ]

    def _shots_admin(self):
        return [
            {
                "url": self._invoice_url(self.inv_view),
                "name": "03_factura_cu_drept.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='button_draft']", "button[name='button_draft_cancel']"],
                "settle": 2000,
            },
            {
                "url": self._invoice_url(self.inv_draft),
                "name": "04_factura_in_ciorna.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_draft']",
                "wait_after": ".o_form_view button[name='action_post']",
                "settle": 2000,
            },
            {
                "url": self._invoice_url(self.inv_cancel),
                "name": "05_factura_anulata.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_draft_cancel']",
                "wait_after": ".o_statusbar_status button.o_arrow_button_current[data-value='cancel']",
                "settle": 2500,
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots_admin_user(), lang=lang)
        self.capture_screenshots(self._shots_operator(), login="operator", lang=lang)
        self.capture_screenshots(self._shots_admin(), lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    def _gif_steps(self):
        menu = self.env.ref("account.menu_finance_receivables")
        action = self.env.ref("account.action_move_out_invoice_type")
        return [
            {"goto": f"action={action.id}&menu_id={menu.id}&id={self.inv_cancel.id}&model=account.move&view_type=form"},
            {"caption": "A posted invoice that has to be withdrawn"},
            {"move": "button[name='button_draft']", "hold": 1500},
            {"caption": "Only authorized users see Reset to Draft"},
            {"move": "button[name='button_draft_cancel']", "hold": 1500},
            {"caption": "Cancel Entry withdraws it in a single step"},
            {
                "click": "button[name='button_draft_cancel']",
                "wait_after": ".o_statusbar_status button.o_arrow_button_current[data-value='cancel']",
                "hold": 1500,
            },
            {"caption": "The invoice is cancelled and keeps its number", "hold": 2000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")  # pagină EN -> static/description/en/demo.gif
