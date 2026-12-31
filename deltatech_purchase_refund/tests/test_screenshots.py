# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO) și ale readme/USAGE.md (EN), pe planul de conturi românesc.
#
# Seed: două comenzi de 10 bucăți, recepționate și facturate integral, din care 3 bucăți s-au
# returnat furnizorului: una în lei (100 lei/buc), una în euro (30 EUR/buc). Factura în euro este de
# acum 10 zile, la cursul 5,00; cursul zilei este 5,10, iar nota de credit îl folosește pe al facturii.
# A treia comandă are și marfă nefacturată (12 cutii de hârtie), și marfă returnată (3 tonere), cu
# opțiunea de documente separate activă: „Creați facturi” se apasă chiar în captura 09.
#
# Rulare (pe o bază nouă, fără date demo):
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_purchase_refund,deltatech_doc_screenshots \
#       --test-tags=/deltatech_purchase_refund:TestPurchaseRefundScreenshots --stop-after-init
import json
import unittest
from datetime import timedelta

from odoo import Command, fields
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


SHOW_AMOUNT_CURRENCY = """(async () => {
    const find = async (selector) => {
        for (let i = 0; i < 50; i++) {
            const element = document.querySelector(selector);
            if (element) return element;
            await new Promise((resolve) => setTimeout(resolve, 200));
        }
        throw new Error(selector);
    };
    (await find(".tab-pane.active .o_optional_columns_dropdown button")).click();
    (await find(".o-dropdown--menu input[name='amount_currency']")).click();
    await find(".tab-pane.active th[data-name='amount_currency']");
    document.body.click();
})()"""


def _new_credit_note(order_name=None):
    """JS: din factura deschisă de pe comandă apasă „Nou” și, opțional, alege comanda pe notă."""
    select = (
        "const input = document.querySelector(\"div[name='purchase_id'] input\");"
        "input.click();"
        "await sleep(2000);"
        f"[...document.querySelectorAll('.o-autocomplete--dropdown-item')]"
        f".find((item) => item.textContent.includes({json.dumps(order_name)})).querySelector('a').click();"
        "await sleep(2500);"
        if order_name
        else ""
    )
    return (
        "(async () => {"
        "const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));"
        "await sleep(2500);"
        "document.querySelector('.o_form_button_create').click();"
        "await sleep(2500);"
        f"{select}"
        "})()"
    )


CREATE_BILLS = """(async () => {
    const find = async (get) => {
        for (let i = 0; i < 50; i++) {
            const element = get();
            if (element) return element;
            await new Promise((resolve) => setTimeout(resolve, 200));
        }
        throw new Error(get);
    };
    const row = await find(() =>
        [...document.querySelectorAll(".o_data_row")].find((item) => item.textContent.includes("P00003"))
    );
    row.querySelector(".o_list_record_selector input").click();
    // butonul apare după selecție, în bara de acțiuni sau direct pe listă
    (await find(() => document.querySelector("button[name='action_create_invoice']"))).click();
    await find(() => document.querySelector("th[data-name='invoice_date']"));
    await new Promise((resolve) => setTimeout(resolve, 1500));
})()"""

WAIT_FOR_CHATTER = """(async () => {
    for (let i = 0; i < 50 && !document.querySelector(".o-mail-Message a[data-oe-model]"); i++) {
        await new Promise((resolve) => setTimeout(resolve, 200));
    }
})()"""

SCROLL_TO_SETTING = """(async () => {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    document.querySelector("#purchase_split_refund").scrollIntoView({block: "center"});
    await new Promise((resolve) => setTimeout(resolve, 500));
})()"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPurchaseRefundScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_purchase_refund"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil; capturile fișei se sar")
        super().setUpClass()
        env = cls.env
        groups = env.ref("purchase.group_purchase_manager") | env.ref("stock.group_stock_manager")
        env.user.group_ids = [Command.link(group.id) for group in groups]
        cls.prepare_ro_company(name="Demo Birotica SRL")
        company = env.company
        cls.admin = env.ref("base.user_admin")
        cls.admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "name": "Maria Ionescu",
                "group_ids": [Command.link(group.id) for group in groups],
            }
        )
        env.user.name = "Andrei Popescu"
        cls.today = fields.Date.context_today(env.user)
        cls.eur = env.ref("base.EUR")
        cls.eur.active = True
        env["res.currency.rate"].search([("currency_id", "=", cls.eur.id)]).unlink()
        env["res.currency.rate"].create(
            [
                {
                    "currency_id": cls.eur.id,
                    "company_id": company.id,
                    "name": date,
                    "inverse_company_rate": rate,
                }
                for date, rate in ((cls.today - timedelta(days=30), 5.0), (cls.today, 5.1))
            ]
        )
        cls.vendor = env["res.partner"].create(
            {
                "name": "Papetărie Exemplu SRL",
                "is_company": True,
                "country_id": env.ref("base.ro").id,
                "city": "Cluj-Napoca",
            }
        )
        cls.tax_21 = env["account.tax"].search(
            [("type_tax_use", "=", "purchase"), ("amount", "=", 21.0), ("company_id", "=", company.id)], limit=1
        )
        cls.account_604 = env["account.account"].search(
            [("code", "=like", "604%"), ("company_ids", "in", company.ids)], order="code", limit=1
        )
        cls.product, cls.toner = env["product.product"].create(
            [
                {
                    "name": name,
                    "type": "consu",
                    "purchase_method": "receive",
                    "supplier_taxes_id": [Command.set(cls.tax_21.ids)],
                    "property_account_expense_id": cls.account_604.id,
                }
                for name in ("Hârtie copiator A4 (cutie)", "Toner imprimantă")
            ]
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        warehouse.in_type_id.with_context(lang="ro_RO").name = "Recepții"
        cls.order, cls.bill = cls._order_with_return("P00001", company.currency_id, 100.0, "FCT-1024")
        cls.order_eur, cls.bill_eur = cls._order_with_return("P00002", cls.eur, 30.0, "FCT-1025")
        cls.order_mixed = cls._mixed_order("P00003", "FCT-1026")
        env.flush_all()

    @classmethod
    def _order_with_return(cls, name, currency, price, reference):
        """Comandă de 10 bucăți recepționate și facturate, din care 3 returnate furnizorului."""
        order = cls.env["purchase.order"].create(
            {
                "name": name,
                "partner_id": cls.vendor.id,
                "currency_id": currency.id,
                "order_line": [
                    Command.create({"product_id": cls.product.id, "product_qty": 10, "price_unit": price}),
                ],
            }
        )
        order.button_confirm()
        picking = order.picking_ids
        picking.move_ids.quantity = 10
        picking.button_validate()
        order.action_create_invoice()
        bill = order.invoice_ids
        bill.write({"invoice_date": cls.today - timedelta(days=10), "ref": reference})
        bill.action_post()
        return_wizard = (
            cls.env["stock.return.picking"].with_context(active_id=picking.id, active_model="stock.picking").create({})
        )
        return_wizard.product_return_moves.quantity = 3
        return_picking = return_wizard._create_return()
        return_picking.move_ids.quantity = 3
        return_picking.button_validate()
        return order, bill

    @classmethod
    def _mixed_order(cls, name, reference):
        """20 de cutii de hârtie, din care 8 facturate, și 10 tonere facturate, din care 3 returnate."""
        order = cls.env["purchase.order"].create(
            {
                "name": name,
                "partner_id": cls.vendor.id,
                "order_line": [
                    Command.create({"product_id": cls.product.id, "product_qty": 20, "price_unit": 100.0}),
                    Command.create({"product_id": cls.toner.id, "product_qty": 10, "price_unit": 50.0}),
                ],
            }
        )
        order.button_confirm()
        receipt = order.picking_ids
        for move in receipt.move_ids:
            move.quantity = 8 if move.product_id == cls.product else 10
        receipt.with_context(skip_backorder=True).button_validate()
        order.action_create_invoice()
        bill = order.invoice_ids
        bill.write({"invoice_date": cls.today - timedelta(days=10), "ref": reference})
        bill.action_post()
        backorder = order.picking_ids - receipt
        backorder.move_ids.quantity = 12
        backorder.button_validate()
        return_wizard = (
            cls.env["stock.return.picking"].with_context(active_id=receipt.id, active_model="stock.picking").create({})
        )
        for line in return_wizard.product_return_moves:
            line.quantity = 3 if line.product_id == cls.toner else 0
        return_picking = return_wizard._create_return()
        return_picking.move_ids.quantity = 3
        return_picking.button_validate()
        return order

    def _capture_split(self, lang):
        """Factură și notă de credit separate, din „Creați facturi”."""
        self.env.company.purchase_split_refund = True
        self.env.flush_all()
        order_action = self.env.ref("purchase.purchase_form_action").id
        previous = self.order_mixed.invoice_ids
        self.capture_screenshots(
            [
                {
                    "url": f"action={self.env.ref('purchase.action_purchase_configuration').id}",
                    "name": "07_setare_documente_separate.png",
                    "wait": "#purchase_split_refund",
                    "eval": SCROLL_TO_SETTING,
                    "highlight": ["#purchase_split_refund"],
                },
                {
                    "url": f"action={order_action}&id={self.order_mixed.id}&model=purchase.order&view_type=form",
                    "name": "08_comanda_mixta.png",
                    "wait": ".o_form_view",
                    "highlight": [".o_data_row td[name='qty_received']", ".o_data_row td[name='qty_invoiced']"],
                },
                {
                    "url": f"action={order_action}&view_type=list",
                    "name": "09_factura_si_nota_de_credit.png",
                    "wait": ".o_list_view",
                    "eval": CREATE_BILLS,
                },
            ],
            lang=lang,
        )
        self.env.invalidate_all()
        documents = self.order_mixed.invoice_ids - previous
        refund = documents.filtered(lambda move: move.move_type == "in_refund")
        self.assertRecordValues(refund, [{"amount_total": 181.5}])
        self.assertRecordValues(documents - refund, [{"move_type": "in_invoice", "amount_total": 1452.0}])
        self.capture_screenshots(
            [
                {
                    "url": f"action={self.env.ref('account.action_move_in_refund_type').id}&id={refund.id}"
                    "&model=account.move&view_type=form",
                    "name": "10_nota_credit_separata.png",
                    "wait": ".o_form_view",
                    "hide_chatter": False,
                    "eval": WAIT_FOR_CHATTER,
                    "highlight": [
                        ".o_data_row td[name='quantity']",
                        ".o-mail-Message:has(a[data-oe-model='account.move'])",
                    ],
                },
            ],
            lang=lang,
        )

    def _create_refund(self, order, reference, bill=None):
        """Nota de credit făcută ca operatorul: document nou și comanda aleasă pe formular."""
        action = order.action_view_invoice()
        with Form(self.env["account.move"].with_context(**action["context"])) as form:
            form.purchase_id = order
            form.ref = reference
            if bill:
                form.invoice_currency_rate = bill.invoice_currency_rate
        refund = form.save()
        refund.action_post()
        self.env.flush_all()
        return refund

    def _capture(self, lang):
        order_action = self.env.ref("purchase.purchase_form_action").id
        order_url = f"action={order_action}&id={self.order.id}&model=purchase.order&view_type=form"
        # Faza 1: comanda cu marfă returnată și nota de credit completată din ea.
        self.capture_screenshots(
            [
                {
                    "url": order_url,
                    "name": "01_comanda_dupa_retur.png",
                    "wait": ".o_form_view",
                    "highlight": [
                        ".o_data_row td[name='qty_received']",
                        ".o_data_row td[name='qty_invoiced']",
                        "button[name='action_view_invoice']",
                    ],
                },
                {
                    "url": order_url,
                    "name": "02_nota_credit_noua.png",
                    "wait": ".o_form_view",
                    "click_btn": "button[name='action_view_invoice']",
                    "eval": _new_credit_note(),
                    "highlight": ["div[name='purchase_id']"],
                },
                {
                    "url": order_url,
                    "name": "03_nota_credit_completata.png",
                    "wait": ".o_form_view",
                    "click_btn": "button[name='action_view_invoice']",
                    "eval": _new_credit_note(self.order.name),
                    "highlight": [".o_data_row td[name='quantity']", "div[name='tax_totals']"],
                },
            ],
            lang=lang,
        )

        refund = self._create_refund(self.order, "NC-77")
        self.assertRecordValues(refund, [{"move_type": "in_refund", "amount_total": 363.0}])
        refund_eur = self._create_refund(self.order_eur, "NC-78", self.bill_eur)
        self.assertRecordValues(refund_eur, [{"amount_total": 108.9, "amount_total_signed": 544.5}])

        # Faza 2: documentele postate.
        self.capture_screenshots(
            [
                self.account_move_shot(refund, "04_nota_contabila.png"),
                {
                    "url": order_url,
                    "name": "05_comanda_dupa_nota_credit.png",
                    "wait": ".o_form_view",
                    "highlight": [".o_data_row td[name='qty_received']", ".o_data_row td[name='qty_invoiced']"],
                },
                # coloana opțională cu suma în valută, lângă debitul și creditul în lei
                dict(self.account_move_shot(refund_eur, "06_nota_contabila_valuta.png"), eval=SHOW_AMOUNT_CURRENCY),
            ],
            lang=lang,
        )

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_fise_split(self):
        self._capture_split("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    def test_capture_usage_split(self):
        self._capture_split("en_US")
