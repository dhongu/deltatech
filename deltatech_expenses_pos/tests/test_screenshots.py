# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots of the consultant sheet (RO, static/description/) and of readme/USAGE.md (EN,
# static/description/en/).
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_expenses_pos,deltatech_doc_screenshots \
#       --test-tags=/deltatech_expenses_pos:TestExpensesPosScreenshots --stop-after-init
import base64
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Helpers run in the page: wait for an element, click it, find an element by its text.
JS_HELPERS = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const wait = async (sel, timeout = 20000) => {
        const start = Date.now();
        while (Date.now() - start < timeout) {
            const el = document.querySelector(sel);
            if (el) { return el; }
            await sleep(100);
        }
        throw new Error('Not found: ' + sel);
    };
    const byText = async (sel, text, timeout = 20000) => {
        const start = Date.now();
        while (Date.now() - start < timeout) {
            const el = [...document.querySelectorAll(sel)].find((e) => text.test(e.textContent));
            if (el) { return el; }
            await sleep(100);
        }
        throw new Error('Not found: ' + sel + ' ' + text);
    };
    const clickText = async (sel, text) => { (await byText(sel, text)).click(); await sleep(600); };
"""

OPEN_POPUP = """
    const openBtn = document.querySelector('.open-register-btn');
    if (openBtn) { openBtn.click(); }
    await wait('.pos-topheader .fa-bars, .pos-topheader .oi-menu, .pos-rightheader button', 40000);
    await sleep(1500);
    const set = async (sel, value, event = 'input') => {
        const el = await wait(sel);
        el.focus(); el.value = value;
        el.dispatchEvent(new Event(event, {bubbles: true}));
        await sleep(200);
    };
    const option = async (sel, text) => {
        const el = await wait(sel);
        await set(sel, [...el.options].find((o) => text.test(o.textContent)).value, 'change');
    };
    [...document.querySelectorAll('.pos-topheader button')].at(-1).click();
    await sleep(600);
"""

CLICK_MENU = """
    await clickText('.o-dropdown--menu .o-dropdown-item', /Cheltuială din sertar|Expense from Drawer/);
    await wait('.o_expense_cash_out');
    await sleep(500);
"""

FILL_EXPENSE = """
    await set('.o_expense_cash_out .input-amount input', '121');
    await option('#expense_category', /Taxi/);
    document.querySelector('#expense_with_vat').click();
    await sleep(300);
    await option('#expense_employee', /Dan Moldovan/);
    await set('#reason', 'Taxi la bancă');
    const files = new DataTransfer();
    files.items.add(new File(['%PDF-1.4'], 'bon_taxi.pdf', {type: 'application/pdf'}));
    const input = document.querySelector('#expense_document');
    input.files = files.files;
    input.dispatchEvent(new Event('change', {bubbles: true}));
    document.activeElement.blur();
    await sleep(300);
"""

FILL_ADVANCE = """
    document.querySelector(".o_expense_cash_out button[name='advance']").click();
    await sleep(300);
    await set('.o_expense_cash_out .input-amount input', '200');
    await option('#expense_employee', /Dan Moldovan/);
    await set('#reason', 'Scule pentru atelier');
    document.activeElement.blur();
    await sleep(300);
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestExpensesPosScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_expenses_pos"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots is not available")
        super().setUpClass()
        cls.prepare_ro_company(name="Magazin Demo SRL")
        company = cls.env.company
        admin = cls.env.ref("base.user_admin")
        admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "name": "Ana Popescu",
                "group_ids": [
                    Command.link(cls.env.ref(group).id)
                    for group in (
                        "point_of_sale.group_pos_manager",
                        "deltatech_expenses.group_expenses_accounting",
                        "account.group_account_manager",
                    )
                ],
            }
        )
        env = cls.env(user=admin, context=dict(cls.env.context, lang="ro_RO", allowed_company_ids=company.ids))

        def account(prefix):
            return env["account.account"].search(
                [("code", "=like", f"{prefix}%"), ("company_ids", "in", company.id)], limit=1
            )

        advance_journal = env["account.journal"].create(
            {
                "name": "Avansuri de trezorerie",
                "code": "AV542",
                "type": "general",
                "default_account_id": account("542").id,
            }
        )
        pos_cash, main_cash = env["account.journal"].create(
            [
                {"name": "Casa magazin", "code": "CMAG", "type": "cash"},
                {"name": "Casierie centrală", "code": "CCEN", "type": "cash"},
            ]
        )
        vat = cls.company_data["default_tax_purchase"]
        env["deltatech.expenses.pos.category"].search([]).active = False
        taxi, _post, _material = env["deltatech.expenses.pos.category"].create(
            [
                {"name": "Taxi", "expense_account_id": account("624").id, "tax_ids": [Command.set(vat.ids)]},
                {"name": "Poștă și curier", "expense_account_id": account("626").id, "tax_ids": [Command.set(vat.ids)]},
                {
                    "name": "Materiale și consumabile",
                    "expense_account_id": account("604").id,
                    "tax_ids": [Command.set(vat.ids)],
                },
            ]
        )
        partner = env["res.partner"].create({"name": "Dan Moldovan"})
        employee = (
            cls.env["hr.employee"]
            .sudo()
            .create({"name": "Dan Moldovan", "company_id": company.id, "work_contact_id": partner.id})
        )
        cls.config = env["pos.config"].create(
            {
                "name": "Magazin Centru",
                "payment_method_ids": [Command.create({"name": "Numerar", "journal_id": pos_cash.id})],
                "expenses_cash_out": True,
                "expenses_cash_out_advance": True,
                "expenses_cash_out_limit": 300,
                "expenses_journal_id": advance_journal.id,
                "expenses_settlement_journal_id": main_cash.id,
            }
        )
        cls.config.open_ui()
        session = cls.config.current_session_id
        session.set_opening_control(500, "")
        extras = {"formattedAmount": "121,00 lei", "translatedType": "out"}
        document = {"name": "bon_taxi.pdf", "data": base64.b64encode(b"%PDF-1.4\n%%EOF\n").decode()}
        expense = {
            "type": "expense",
            "category_id": taxi.id,
            "employee_id": employee.id,
            "with_vat": True,
            "document": document,
        }
        session.try_cash_in_out("out", 121, "Taxi la bancă", False, {**extras, "expense": expense})
        cls.deduction = env["deltatech.expenses.deduction"].search(
            [("pos_cash_line_id", "in", session.statement_line_ids.ids)]
        )
        env.flush_all()

    def _pos(self, name, body, highlight, **extra):
        return {
            "path": f"/pos/ui/{self.config.id}",
            "name": name,
            "wait": ".open-register-btn, .product-screen",
            "timeout": 60000,
            "eval": "async () => {" + JS_HELPERS + OPEN_POPUP + body + "}",
            "eval_wait": 500,
            "settle": 800,
            "highlight": highlight,
            **extra,
        }

    def _shots(self):
        ref = self.env.ref
        menu = ref("point_of_sale.menu_point_root").id
        settings = ref("point_of_sale.action_pos_configuration").id
        categories = ref("deltatech_expenses_pos.action_expenses_pos_category").id
        deductions = ref("deltatech_expenses.action_deltatech_expenses_deduction").id
        return [
            {
                "url": f"action={settings}&menu_id={menu}&model=res.config.settings&view_type=form",
                "name": "01_setari_casa.png",
                "wait": "#pos_expenses_cash_out",
                "timeout": 60000,
                "eval": "document.querySelector('#pos_expenses_cash_out').scrollIntoView({block: 'center'})",
                "highlight": ["#pos_expenses_cash_out"],
                "settle": 2500,
            },
            {
                "url": f"action={categories}&menu_id={menu}&view_type=list",
                "name": "02_categorii.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": ["th[data-name='needs_deduction']"],
                "settle": 1000,
            },
            self._pos(
                "03_meniu_pos.png",
                "[...document.querySelectorAll('.o-dropdown--menu .o-dropdown-item')]"
                ".find((e) => /Cheltuială din sertar|Expense from Drawer/.test(e.textContent)).id = 'expense_menu';",
                ["#expense_menu"],
            ),
            self._pos(
                "04_plata_bon.png",
                CLICK_MENU + FILL_EXPENSE,
                ["#expense_category", ".o_expense_cash_out .form-check", "#expense_employee"],
            ),
            self._pos(
                "05_avans_angajat.png", CLICK_MENU + FILL_ADVANCE, ["button[name='advance']", "#expense_employee"]
            ),
            {
                "url": f"action={deductions}&id={self.deduction.id}&model=deltatech.expenses.deduction&view_type=form",
                "name": "06_decont.png",
                "wait": ".o_form_view .o_data_row",
                "highlight": ["div[name='pos_session_name']", "div[name='expenses_line_ids'] table"],
                "settle": 1500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 800), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 800), hide_systray=True, lang="en_US")
