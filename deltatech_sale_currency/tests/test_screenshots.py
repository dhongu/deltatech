# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO, static/description/), pe „RO Company”, în RON, pe planul de conturi RO.
#
# Cursurile din seed: 4,98 lei pentru facturile de azi și 4,97 pentru cele de ieri (în Odoo 20 un curs se
# aplică din ziua de după data lui). Exemplul cu avans folosește cursuri rotunde, scrise de mână: 5,00 la
# avans și 4,00 la factura finală, ca în tabelele din fișă.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> --without-demo \
#       -i deltatech_sale_currency,sale_management,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_currency:TestSaleCurrencyScreenshots --stop-after-init
import unittest
from datetime import timedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleCurrencyScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_sale_currency"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        company = cls.company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("sales_team.group_sale_manager", "account.group_account_manager"):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
            env.user.group_ids = [Command.link(env.ref(xmlid).id)]
        env.flush_all()
        chart = env["account.chart.template"].with_company(company)
        # avansurile clienților merg pe 419, ca în monografia din fișă
        cls.account_419 = env["account.account"].search(
            [("code", "=like", "419%"), ("company_ids", "in", company.id)], limit=1
        )
        company.downpayment_account_id = cls.account_419

        cls.today = fields.Date.context_today(admin)
        eur = env.ref("base.EUR")
        eur.active = True
        eur.rate_ids.sudo().unlink()
        env["res.currency.rate"].sudo().create(
            [
                {
                    "name": cls.today - timedelta(days=days),
                    "rate": 1 / rate,
                    "currency_id": eur.id,
                    "company_id": company.id,
                }
                for days, rate in ((1, 4.98), (2, 4.97))
            ]
        )
        cls.pricelist = env["product.pricelist"].create(
            {"name": "Listă EUR", "currency_id": eur.id, "company_id": company.id}
        )
        cls.product = env["product.product"].create(
            {
                "name": "Pompă de apă 1,5 kW",
                "type": "consu",
                "invoice_policy": "order",
                "list_price": 498.0,
                "taxes_id": [Command.set(chart.ref("tvac_21").ids)],
                "company_id": company.id,
            }
        )
        cls.customer = env["res.partner"].create(
            {"name": "Agro Prod SRL", "city": "Ploiești", "country_id": env.ref("base.ro").id, "lang": "ro_RO"}
        )

        # documentele se creează ca Mitchell Admin, în română: chatter-ul și linia de ajustare apar ca la client
        cls.activate_ro_lang()
        admin.lang = "ro_RO"
        cls.env = cls.env(user=admin, context=dict(cls.env.context, lang="ro_RO", allowed_company_ids=company.ids))
        cls.customer_2 = cls.customer.copy({"name": "Ferma Verde SRL", "city": "Buzău"})

        cls.order = cls._order(1)
        cls.order_to_invoice = cls._order(1)
        cls.invoice = cls._order(1)._create_invoices()
        # data facturii scrisă în formular: cursul și prețurile o urmează
        cls.invoice_yesterday = cls._order(1)._create_invoices()
        cls.invoice_yesterday.invoice_date = cls.today - timedelta(days=1)
        cls.invoice_yesterday._onchange_invoice_date()
        cls.invoice_typed = cls._typed(cls._order(1)._create_invoices(), 5.10)
        # data schimbată în afara formularului (lot, RPC): ciorna rămâne la cursul vechi
        cls.invoice_stale = cls._order(1)._create_invoices()
        cls.invoice_stale.invoice_date = cls.today - timedelta(days=1)
        cls.invoice_reconverted = cls._order(1, cls.customer_2)._create_invoices()
        cls.invoice_reconverted.invoice_date = cls.today - timedelta(days=1)
        cls.invoice_reconverted.action_post()

        order = cls._order(2)
        # suma fixă a avansului este cu TVA: 121 EUR = 100 EUR bază + 21% TVA
        cls.advance = cls._advance(order, 121.0)
        cls._typed(cls.advance, 5.00).action_post()
        cls.final = cls._typed(order._create_invoices(final=True), 4.00)
        cls.final.action_post()
        env.flush_all()

    @classmethod
    def _order(cls, qty, customer=None):
        order = cls.env["sale.order"].create(
            {
                "partner_id": (customer or cls.customer).id,
                "pricelist_id": cls.pricelist.id,
                "order_line": [
                    Command.create({"product_id": cls.product.id, "product_uom_qty": qty, "price_unit": 100.0})
                ],
            }
        )
        order.action_confirm()
        return order

    @classmethod
    def _typed(cls, invoice, rate):
        invoice.sale_customer_rate = rate
        invoice._onchange_sale_customer_rate()
        return invoice

    @classmethod
    def _advance(cls, order, amount):
        wizard = (
            cls.env["sale.advance.payment.inv"]
            .with_context(active_model="sale.order", active_ids=order.ids, active_id=order.id)
            .create({"advance_payment_method": "fixed", "fixed_amount": amount})
        )
        wizard.create_invoices()
        return order.invoice_ids

    def _order_shot(self, order, name, **extra):
        action = self.env.ref("sale.action_orders")
        menu = self.env.ref("sale.sale_menu_root")
        return {
            "url": f"action={action.id}&menu_id={menu.id}&id={order.id}&model=sale.order&view_type=form",
            "name": name,
            **extra,
        }

    def _invoice_shot(self, move, name, **extra):
        action = self.env.ref("account.action_move_out_invoice")
        menu = self.env.ref("account.menu_finance")
        return {
            "url": f"action={action.id}&menu_id={menu.id}&id={move.id}&model=account.move&view_type=form",
            "name": name,
            "wait": ".o_form_view",
            "settle": 2000,
            **extra,
        }

    def _shots(self):
        wizard_action = self.env.ref("sale.action_view_sale_advance_payment_inv")
        rate = "div[name='sale_customer_rate_div']"
        price = "div[name='invoice_line_ids'] td[name='price_unit']"
        return [
            self._order_shot(self.order, "01_comanda_eur.png", highlight=["div[name='pricelist_id']"]),
            self._order_shot(
                self.order_to_invoice,
                "02_creare_factura.png",
                click_btn=f"button[name='{wizard_action.id}']",
                wait_after=".modal .o_form_view",
            ),
            self._invoice_shot(self.invoice, "03_factura_lei.png", highlight=[rate, price]),
            self._invoice_shot(
                self.invoice_yesterday, "04_data_facturii.png", highlight=["div[name='invoice_date']", rate, price]
            ),
            self._invoice_shot(self.invoice_typed, "05_curs_convenit.png", highlight=[rate, price]),
            self._invoice_shot(
                self.invoice_stale, "06_avertisment_data.png", highlight=["button[name='action_sale_currency_reprice']"]
            ),
            self._invoice_shot(
                self.invoice_reconverted, "07_validare_reconversie.png", hide_chatter=False, highlight=[rate, price]
            ),
            self._invoice_shot(self.advance, "08_factura_avans.png", highlight=[rate, price]),
            self._invoice_shot(self.final, "09_factura_finala.png", highlight=[rate]),
            self.account_move_shot(self.final, "10_nota_factura_finala.png", full=False),
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.assertAlmostEqual(self.invoice.invoice_line_ids.price_unit, 498.0, 2)
        self.assertAlmostEqual(self.invoice_yesterday.invoice_line_ids.price_unit, 497.0, 2)
        self.assertAlmostEqual(self.invoice_typed.invoice_line_ids.price_unit, 510.0, 2)
        self.assertTrue(self.invoice_stale.sale_currency_stale)
        self.assertAlmostEqual(self.final.amount_untaxed, 400.0, 2)
        self.assertAlmostEqual(self.final.amount_total, 484.0, 2)
        self.capture_screenshots(self._shots(), hide_systray=True)
