# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Termene de plată în rate generate dintr-un asistent" —
# generate în timpul testelor, pe compania „Demo Rate SRL" în RON: în RO pentru fișă
# și în EN (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează un termen de plată nou, cu linia implicită (100% la emitere), pe care se
# deschide asistentul „Generare rate", și un termen generat deja de asistent (avans 30%
# + 3 rate pe 15 ale lunilor următoare). Termenul generat e folosit pe o comandă de
# vânzare confirmată și facturată și pe o a doua factură a aceluiași client, ambele
# postate, ca butoanele „Rate" de pe factură și de pe partener să aibă ce lista.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_payment_term,sale_management,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init --http-port=8987 --gevent-port=8988
import unittest

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

TERM_NAME = "Avans 30% + 3 rate lunare"

# Completează asistentul deschis în dialog: numărul de rate, avansul și ziua din lună.
# Câmpurile numerice Odoo preiau valoarea la evenimentul „change".
FILL_WIZARD = """async () => {
    const set = (name, value) => {
        const input = document.querySelector(`.modal div[name='${name}'] input`);
        input.value = value;
        input.dispatchEvent(new Event('input', {bubbles: true}));
        input.dispatchEvent(new Event('change', {bubbles: true}));
    };
    set('rate', '3');
    set('advance', '30');
    set('day_of_the_month', '15');
    await new Promise((r) => setTimeout(r, 800));
}"""

# Odoo 20 Enterprise (account_accountant): lista notelor contabile are în dreapta panoul de
# previzualizare a atașamentelor, care strâmtează coloanele; îl ascundem înainte de captură.
HIDE_PREVIEW = """async () => {
    const style = document.createElement('style');
    style.textContent = '.o_attachment_preview, .o_popout_icon {display: none !important}';
    document.head.appendChild(style);
    await new Promise((r) => setTimeout(r, 500));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPaymentTermScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_payment_term"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Rate SRL")
        env = cls.env
        company = env.company
        # capturile se fac cu admin: îl punem pe compania testului (RON), cu drepturi pe Vânzări
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        sale_manager = env.ref("sales_team.group_sale_manager")
        env.user.group_ids = [Command.link(sale_manager.id)]
        admin.group_ids = [Command.link(sale_manager.id)]

        # termenul pe care se deschide asistentul: linia implicită, 100% la emitere
        cls.term_new = env["account.payment.term"].create({"name": TERM_NAME})

        # același termen, generat deja de asistent (pașii 3–7)
        cls.term_rates = env["account.payment.term"].create({"name": TERM_NAME})
        env["account.payment.term.rate.wizard"].with_context(
            active_model="account.payment.term", active_id=cls.term_rates.id
        ).create(
            {"name": TERM_NAME, "value": "percent", "rate": 3, "advance": 30.0, "day_of_the_month": 15}
        ).do_create_rate()

        env["product.pricelist"].search([("company_id", "in", [company.id, False])]).write({"name": "Listă standard"})

        cls.customer = env["res.partner"].create({"name": "Mobila Confort SRL", "city": "Cluj-Napoca", "lang": "ro_RO"})
        cls.product = env["product.product"].create(
            {
                "name": "Canapea extensibilă Milano",
                "type": "consu",
                "list_price": 10000.0,
                "invoice_policy": "order",
                "taxes_id": [Command.set(cls.tax_sale_a.ids)],
            }
        )
        cls.product_2 = env["product.product"].create(
            {
                "name": "Masă extensibilă Verona",
                "type": "consu",
                "list_price": 5000.0,
                "invoice_policy": "order",
                "taxes_id": [Command.set(cls.tax_sale_a.ids)],
            }
        )

        # factura de azi și una din luna trecută, cu avansul deja scadent
        invoice_date = fields.Date.today()

        cls.order = env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "payment_term_id": cls.term_rates.id,
                "order_line": [Command.create({"product_id": cls.product.id, "product_uom_qty": 1})],
            }
        )
        cls.order.action_confirm()
        cls.invoice = cls.order._create_invoices()
        cls.invoice.invoice_date = invoice_date
        cls.invoice.action_post()

        cls.invoice_2 = env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.customer.id,
                "invoice_date": invoice_date - relativedelta(months=1),
                "invoice_payment_term_id": cls.term_rates.id,
                "invoice_line_ids": [Command.create({"product_id": cls.product_2.id, "quantity": 1})],
            }
        )
        cls.invoice_2.action_post()
        env.flush_all()

    def _term_url(self, term):
        action = self.env.ref("account.action_payment_term_form")
        menu = self.env.ref("account.menu_action_payment_term_form")
        return f"action={action.id}&menu_id={menu.id}&id={term.id}&model=account.payment.term&view_type=form"

    def _invoice_url(self, invoice):
        action = self.env.ref("account.action_move_out_invoice_type")
        menu = self.env.ref("account.menu_action_move_out_invoice_type")
        return f"action={action.id}&menu_id={menu.id}&id={invoice.id}&model=account.move&view_type=form"

    def _partner_url(self, partner):
        action = self.env.ref("account.res_partner_action_customer")
        menu = self.env.ref("account.menu_account_customer")
        return f"action={action.id}&menu_id={menu.id}&id={partner.id}&model=res.partner&view_type=form"

    def _create_rate_btn(self):
        wizard_action = self.env.ref("deltatech_payment_term.action_account_payment_term_rate_wizard")
        return f".o_form_statusbar button[name='{wizard_action.id}']"

    def _shots(self):
        order_action = self.env.ref("sale.action_orders")
        order_menu = self.env.ref("sale.menu_sale_order")
        return [
            {
                "url": self._term_url(self.term_new),
                "name": "01_termen_plata_generare_rate.png",
                "wait": ".o_form_view",
                "highlight": self._create_rate_btn(),
            },
            {
                "url": self._term_url(self.term_new),
                "name": "02_asistent_rate.png",
                "wait": ".o_form_view",
                "click_btn": self._create_rate_btn(),
                "wait_after": ".modal div[name='day_of_the_month']",
                "eval": FILL_WIZARD,
                "eval_wait": 1200,
                "highlight": [
                    ".modal div[name='value']",
                    ".modal div[name='day_of_the_month']",
                    ".modal div[name='rate']",
                    ".modal div[name='advance']",
                    ".modal button[name='do_create_rate']",
                ],
            },
            {
                "url": self._term_url(self.term_rates),
                "name": "03_termen_plata_rate_generate.png",
                "wait": ".o_form_view",
                "full": True,
                "highlight": ["div[name='line_ids']"],
            },
            {
                "url": (
                    f"action={order_action.id}&menu_id={order_menu.id}&id={self.order.id}"
                    "&model=sale.order&view_type=form"
                ),
                "name": "04_comanda_vanzare_in_rate.png",
                "wait": ".o_form_view",
                # eticheta, nu căsuța: bulina ar acoperi bifa
                "highlight": ["div[name='payment_term_id']", "label.o_form_label[for^='sale_in_rates']"],
            },
            {
                "url": self._invoice_url(self.invoice),
                "name": "05_factura_in_rate.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='view_rate']", "label.o_form_label[for^='in_rates']"],
            },
            {
                "url": self._invoice_url(self.invoice),
                "name": "06_factura_lista_rate.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='view_rate']",
                "wait_after": ".o_list_view",
                "eval": HIDE_PREVIEW,
            },
            {
                "url": self._partner_url(self.customer),
                "name": "07_partener_buton_rate.png",
                "wait": ".o_form_view",
                "highlight": "button[name='view_rate']",
            },
            {
                "url": self._partner_url(self.customer),
                "name": "08_partener_lista_rate.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='view_rate']",
                "wait_after": ".o_list_view",
                "eval": HIDE_PREVIEW,
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        btn = self._create_rate_btn()
        return [
            {"goto": self._term_url(self.term_new), "wait": ".o_form_view"},
            {"caption": "A payment term starts with a single line", "hold": 1800},
            {"caption": "The wizard builds the installments", "click": btn, "wait_after": ".modal .o_form_view"},
            {"caption": "Three monthly rates after a 30% advance"},
            {"type": "3", "into": ".modal div[name='rate'] input", "clear": True},
            {"type": "30", "into": ".modal div[name='advance'] input", "clear": True},
            {"caption": "Each rate falls on the 15th of the month"},
            {"type": "15", "into": ".modal div[name='day_of_the_month'] input", "clear": True, "hold": 800},
            {
                "caption": "One click writes the whole schedule",
                "click": ".modal button[name='do_create_rate']",
                # după închiderea dialogului, formularul termenului se reîncarcă cu 4 linii
                "wait_after": "div[name='line_ids'] tr.o_data_row:nth-child(4)",
                "hold": 1200,
            },
            {"caption": "Advance first, then a rate on each 15th", "move": "div[name='line_ids']", "hold": 2500},
            {"goto": self._invoice_url(self.invoice), "wait": ".o_form_view"},
            {"caption": "On the invoice, Rates lists every due date", "hold": 1500},
            {"click": "button[name='view_rate']", "wait_after": ".o_list_view"},
            {"eval": HIDE_PREVIEW, "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
