# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Restricționarea termenelor de plată" — generate în RO
# (fișă) și EN (USAGE.md), plus GIF-ul demo EN.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_payment_term_restrict,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import Command, fields
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

TERM = ".o_form_sheet .o_field_widget[name='{}']:not(.o_invisible_modifier)"
PARTNER_TERM = ".o_field_widget[name='property_payment_term_id']:not(.o_invisible_modifier)"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPaymentTermRestrictScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_payment_term_restrict"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Contab SRL")
        env = cls.env
        company = env.company
        cls.group = env.ref("deltatech_payment_term_restrict.group_payment_term")
        cls.admin = env.ref("base.user_admin")
        cls.admin.write(
            {
                "company_ids": [(4, company.id)],
                "company_id": company.id,
                "name": "Maria Ionescu",
                "group_ids": [(4, cls.group.id)],
            }
        )
        # agent de vânzări cu drept de facturare, fără dreptul de a modifica termenele de plată
        cls.operator = new_test_user(
            env,
            login="operator",
            name="Ion Popescu",
            groups="base.group_partner_manager,sales_team.group_sale_salesman_all_leads,account.group_account_invoice",
            company_id=company.id,
            company_ids=[(6, 0, company.ids)],
        )

        cls.term = env.ref("account.account_payment_term_30days")
        cls.client = env["res.partner"].create(
            {
                "name": "Alfa Distribuție SRL",
                "is_company": True,
                "lang": "ro_RO",
                "property_payment_term_id": cls.term.id,
            }
        )
        cls.paint = env["product.product"].create({"name": "Vopsea lavabilă 15 L", "list_price": 120})
        cls.order = (
            env["sale.order"]
            .sudo()
            .create(
                {
                    "partner_id": cls.client.id,
                    "order_line": [Command.create({"product_id": cls.paint.id, "product_uom_qty": 5})],
                }
            )
        )
        cls.invoice = env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.client.id,
                "invoice_date": fields.Date.context_today(env["account.move"]),
                "invoice_line_ids": [Command.create({"product_id": cls.paint.id, "quantity": 5, "price_unit": 120})],
            }
        )
        env.flush_all()

    def _form_url(self, xmlid, record):
        action = self.env.ref(xmlid)
        return f"action={action.id}&id={record.id}&model={record._name}&view_type=form"

    def _shots_admin_user(self):
        # câmpul generat de widgetul drepturilor pentru grupurile fără privilegiu (Extra drepturi)
        field = f"field_group_{self.group.id}"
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

    def _shots_pair(self, suffix):
        def open_list(selector):
            # cu drept: lista de termeni deschisă arată că se poate alege
            # (eval rulează după click_tab, click_btn înainte)
            # pauza lasă tab-ul să se randeze înainte de click și de evidențiere
            click = f'document.querySelector("{selector} input").click();' if suffix == "cu_drept" else ""
            return {"eval": f"(async () => {{ await new Promise((r) => setTimeout(r, 1000)); {click} }})()"}

        return [
            {
                "url": self._form_url("account.res_partner_action_customer", self.client),
                "name": f"02_partener_{suffix}.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Vânzări & Achiziții", "en_US": "Sales & Purchase"},
                "highlight": [PARTNER_TERM],
                "settle": 2000,
                **open_list(PARTNER_TERM),
            },
            {
                "url": self._form_url("sale.action_quotations_with_onboarding", self.order),
                "name": f"03_comanda_{suffix}.png",
                "wait": ".o_form_view",
                "highlight": [TERM.format("payment_term_id")],
                "settle": 2000,
                **open_list(TERM.format("payment_term_id")),
            },
            {
                "url": self._form_url("account.action_move_out_invoice_type", self.invoice),
                "name": f"04_factura_{suffix}.png",
                "wait": ".o_form_view",
                "highlight": [TERM.format("invoice_payment_term_id")],
                "settle": 2000,
                **open_list(TERM.format("invoice_payment_term_id")),
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots_admin_user(), lang=lang)
        self.capture_screenshots(self._shots_pair("fara_drept"), login="operator", lang=lang)
        self.capture_screenshots(self._shots_pair("cu_drept"), lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    def _gif_steps(self):
        term = TERM.format("invoice_payment_term_id")
        return [
            {"goto": self._form_url("account.action_move_out_invoice_type", self.invoice)},
            {"caption": "A draft invoice with the customer's payment term"},
            {"move": term, "hold": 1500},
            {"caption": "Only users in the dedicated group can change it"},
            {"click": f"{term} input", "wait_after": ".o-autocomplete--dropdown-menu", "hold": 1200},
            {"click": ".o-autocomplete--dropdown-menu a:has-text('Immediate')", "hold": 1500},
            {"caption": "Other users see the payment term read-only", "hold": 2000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")  # pagină EN -> static/description/en/demo.gif
