# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots of the consultant sheet: Romanian for the sheet (static/description/), English for
# readme/USAGE.md (static/description/en/), plus the demo GIF of the Apps page (en/demo.gif).
#
# Seeds: the 2026 Romanian public holidays on the company, a payment term with a line in
# working days and a line in calendar days moved to the next working day, a 45 working
# days term (legal ceiling warning) and an invoice issued before Easter with the first term.
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_payment_term_working_days,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

RO_HOLIDAYS_2026 = [
    (date(2026, 1, 1), "Anul Nou"),
    (date(2026, 1, 2), "Anul Nou (a doua zi)"),
    (date(2026, 1, 6), "Boboteaza"),
    (date(2026, 1, 7), "Sfântul Ioan Botezătorul"),
    (date(2026, 1, 24), "Ziua Unirii Principatelor Române"),
    (date(2026, 4, 10), "Vinerea Mare"),
    (date(2026, 4, 12), "Paștele"),
    (date(2026, 4, 13), "A doua zi de Paști"),
    (date(2026, 5, 1), "Ziua Muncii"),
    (date(2026, 5, 31), "Rusaliile"),
    (date(2026, 6, 1), "Ziua Copilului, A doua zi de Rusalii"),
    (date(2026, 8, 15), "Adormirea Maicii Domnului"),
    (date(2026, 11, 30), "Sfântul Andrei"),
    (date(2026, 12, 1), "Ziua Națională a României"),
    (date(2026, 12, 25), "Crăciunul"),
    (date(2026, 12, 26), "A doua zi de Crăciun"),
]

# The Due Date column of the journal items is optional and hidden by default (the tax grids are
# hidden instead), and a scripted click
# does not open the column menu: the column is saved as shown in the list preferences of the
# renderer, then the tab is switched back and forth for the list to be mounted again with it.
SHOW_DUE_DATE = """(async () => {
    const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const tab = (name) => document.querySelector(`.o_notebook .nav-link[name='${name}']`);
    const activate = async (name) => {
        for (let i = 0; i < 30 && !tab(name)?.classList.contains("active"); i++) {
            tab(name)?.click();
            await pause(300);
        }
        await pause(500);
    };
    await activate("aml_tab");
    const renderers = [];
    const walk = (node) => {
        const comp = node.component;
        if (comp && comp.saveOptionalActiveFields && comp.keyOptionalFields.includes(",line_ids,list,")) {
            renderers.push(comp);
        }
        Object.values(node.children || {}).forEach(walk);
    };
    walk(odoo.__WOWL_DEBUG__.root.__owl__);
    for (const renderer of renderers) {
        renderer.optionalActiveFields.date_maturity = true;
        // the tax grids are not needed here and leave the Due Date column too narrow
        renderer.optionalActiveFields.tax_tag_ids = false;
        renderer.saveOptionalActiveFields(
            renderer.allColumns.filter((col) => col.optional && renderer.optionalActiveFields[col.name])
        );
    }
    await activate("invoice_tab");
    await activate("aml_tab");
    // the list keeps the column widths of its first rendering: room for the full column title
    document.querySelectorAll(".o_notebook th[data-name='date_maturity']").forEach((th) => {
        th.style.width = "150px";
        th.style.minWidth = "150px";
    });
    // the numbered badge of a highlighted cell is not clipped by the cell
    const style = document.createElement("style");
    style.textContent = ".o_list_table td.o_data_cell { overflow: visible !important; }";
    document.head.appendChild(style);
    await pause(300);
})()"""

# The numbered badge of a highlighted list cell sits over its top left corner: the cells of the
# lists must not clip it.
UNCLIP_CELLS = """(() => {
    const style = document.createElement("style");
    style.textContent = ".o_list_table td.o_data_cell { overflow: visible !important; }";
    document.head.appendChild(style);
})()"""

# The browser of the screenshots runs in UTC: the public holidays (midnight in Bucharest) are shown
# in the Bucharest time zone, then the list is loaded again through the view switcher.
SHOW_BUCHAREST_TIME = """(async () => {
    const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    luxon.Settings.defaultZone = "Europe/Bucharest";
    for (const view of ["calendar", "list"]) {
        for (let i = 0; i < 20 && !document.querySelector(`.o_${view}_view`); i++) {
            document.querySelector(`.o_switch_view.o_${view}`).click();
            await pause(300);
        }
    }
    await pause(800);
})()"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPaymentTermWorkingDaysScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_payment_term_working_days"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Termene SRL")
        # the public holidays are shown in the time zone of the user: midnight in Bucharest
        cls.env.ref("base.user_admin").write(
            {"company_ids": [(4, company.id)], "company_id": company.id, "tz": "Europe/Bucharest"}
        )
        env = cls.env

        company.tz = "Europe/Bucharest"
        tz = ZoneInfo("Europe/Bucharest")
        env["resource.calendar.leaves"].create(
            [
                {
                    "name": name,
                    "company_id": company.id,
                    "calendar_id": False,
                    "date_from": datetime.combine(day, time.min, tzinfo=tz).astimezone(UTC).replace(tzinfo=None),
                    "date_to": (datetime.combine(day, time.max, tzinfo=tz) - timedelta(microseconds=999999))
                    .astimezone(UTC)
                    .replace(tzinfo=None),
                    "count_as": "absence",
                }
                for day, name in RO_HOLIDAYS_2026
            ]
        )

        cls.term = env["account.payment.term"].create(
            {
                "name": "Avans 50% în 3 zile lucrătoare, rest la 30 de zile",
                "postpone_to_working_day": True,
                "line_ids": [
                    Command.create({"value": "percent", "value_amount": 50.0, "nb_days": 3, "day_count": "working"}),
                    Command.create({"value": "percent", "value_amount": 50.0, "nb_days": 30, "day_count": "calendar"}),
                ],
            }
        )
        cls.term_long = env["account.payment.term"].create(
            {
                "name": "45 de zile lucrătoare",
                "line_ids": [
                    Command.create({"value": "percent", "value_amount": 100.0, "nb_days": 45, "day_count": "working"})
                ],
            }
        )
        # a service is income from services rendered: 704, not 707 (sale of goods)
        income_704 = env["account.account"].search(
            [("code", "=like", "704%"), ("company_ids", "in", company.id)], limit=1
        )
        product = env["product.product"].create(
            {"name": "Servicii de consultanță", "type": "service", "property_account_income_id": income_704.id}
        )
        # the Preview of the payment terms is computed for the invoice date of the example
        env.ref("account.action_payment_term_form").context = "{'example_date': '2026-04-09'}"
        partner = env["res.partner"].create(
            {"name": "Client Demo SRL", "country_id": env.ref("base.ro").id, "lang": "ro_RO"}
        )
        # Thursday before Easter: the first rate skips Good Friday, Easter and Easter Monday,
        # the second one (30 days, Saturday 09.05) moves to Monday 11.05
        cls.invoice = cls._create_invoice(
            partner_id=partner,
            invoice_date="2026-04-09",
            invoice_payment_term_id=cls.term,
            invoice_line_ids=[Command.create({"product_id": product.id, "quantity": 1, "price_unit": 1000.0})],
            post=True,
        )
        # draft without a date: the due dates are computed again when it is confirmed
        cls.invoice_blocked = cls._create_invoice(
            partner_id=partner,
            invoice_date=False,
            invoice_payment_term_id=cls.term,
            invoice_line_ids=[Command.create({"product_id": product.id, "quantity": 1, "price_unit": 1000.0})],
        )
        # the label of the sales tax on the printed invoice, in the language of the screenshot
        tax = cls.invoice.invoice_line_ids.tax_ids
        tax.with_context(lang="ro_RO").invoice_label = "TVA 21%"
        tax.with_context(lang="en_US").invoice_label = "VAT 21%"

    def _shots(self):
        env = self.env
        leaves = env.ref("resource.action_resource_calendar_leave_tree").id
        leaves_menu = env.ref("resource.menu_view_resource_calendar_leaves_search").id
        # opened through the action, else the breadcrumb shows the "New" chip on a saved record
        terms = env.ref("account.action_payment_term_form").id
        invoices = env.ref("account.action_move_out_invoice").id
        return [
            # 1. the public holidays of the company, read by the module
            {
                "url": f"action={leaves}&menu_id={leaves_menu}&view_type=list",
                "name": "01_sarbatori_legale.png",
                "wait": ".o_list_view",
                "eval": SHOW_BUCHAREST_TIME,
                "settle": 1500,
            },
            # 2. the payment term: a line in working days, a line in calendar days, the move option
            {
                "url": f"action={terms}&id={self.term.id}&model=account.payment.term&view_type=form",
                "name": "02_termen_zile_lucratoare.png",
                "wait": ".o_form_view",
                "eval": UNCLIP_CELLS,
                # the Count cells, not the rows: the badge of a row is cut at the left edge
                "highlight": [
                    "div[name='line_ids'] tr.o_data_row td[name='day_count']",
                    "div[name='postpone_to_working_day']",
                ],
                "settle": 2000,
                "full": True,
            },
            # 3. the legal ceiling warning on a 45 working days term
            {
                "url": f"action={terms}&id={self.term_long.id}&model=account.payment.term&view_type=form",
                "name": "03_avertisment_plafon_legal.png",
                "wait": ".o_form_view",
                "highlight": [".o_form_sheet .alert-warning"],
                "settle": 2000,
                "full": True,
            },
            # 4. the posted invoice: the receivable lines carry the moved due dates
            {
                "url": f"action={invoices}&id={self.invoice.id}&model=account.move&view_type=form",
                "name": "04_factura_scadente.png",
                "wait": ".o_form_view",
                "click_tab": "Journal Items",
                "eval": SHOW_DUE_DATE,
                "eval_wait": 500,
                "highlight": ["div[name='line_ids'] tr.o_data_row:nth-child(n+3) td[name='date_maturity']"],
                "settle": 2500,
                "full": True,
            },
            # 5. the printed invoice lists the installments with their due dates
            self.report_shot("account.report_invoice", self.invoice, "05_factura_tiparita.png"),
        ]

    def _capture(self, **options):
        self.capture_screenshots(self._shots(), viewport=(1500, 1000), **options)
        # 6. a working schedule without any working time: the invoice cannot be confirmed
        self.env.company.resource_calendar_id.attendance_ids.unlink()
        self.env.flush_all()
        invoices = self.env.ref("account.action_move_out_invoice").id
        self.capture_screenshots(
            [
                {
                    "url": f"action={invoices}&id={self.invoice_blocked.id}&model=account.move&view_type=form",
                    "name": "06_program_fara_zile_lucratoare.png",
                    "wait": ".o_form_view",
                    "click_btn": "button[name='action_post']",
                    "wait_after": ".o_form_view",
                    "settle": 4000,
                }
            ],
            viewport=(1500, 1000),
            **options,
        )

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        env = self.env
        terms = env.ref("account.action_payment_term_form").id
        terms_menu = env.ref("account.menu_action_payment_term_form").id
        invoices = env.ref("account.action_move_out_invoice").id
        invoices_menu = env.ref("account.menu_action_move_out_invoice_type").id
        return [
            {
                "goto": f"action={terms}&menu_id={terms_menu}&id={self.term.id}&model=account.payment.term&view_type=form"
            },
            {"caption": "Each line counts calendar or working days", "hold": 600},
            {"move": "div[name='line_ids'] tr.o_data_row:first-child td[name='day_count']", "hold": 1800},
            {"caption": "Due dates can move off weekends and holidays"},
            {"move": "div[name='postpone_to_working_day']", "hold": 2000},
            {
                "goto": f"action={invoices}&menu_id={invoices_menu}&id={self.invoice.id}"
                "&model=account.move&view_type=form"
            },
            {"caption": "An invoice issued on the Thursday before Easter", "hold": 1500},
            {"click": ".o_notebook .nav-link[name='aml_tab']", "wait_after": "div[name='line_ids']"},
            {"eval": SHOW_DUE_DATE, "hold": 800},
            {"caption": "Easter is skipped, Saturday becomes Monday"},
            {"move": "div[name='line_ids'] tr.o_data_row:nth-child(3) td[name='date_maturity']", "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
