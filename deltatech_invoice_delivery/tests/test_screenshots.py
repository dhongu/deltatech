# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Livrare din factură" — generate în RO (fișă) și EN (USAGE.md).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_invoice_delivery,l10n_ro_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest
from datetime import timedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestInvoiceDeliveryScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_invoice_delivery"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Comerț SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [(4, company.id)], "company_id": company.id, "name": "Maria Ionescu"})
        # factura creează comanda și livrarea cu drepturile utilizatorului care o confirmă
        for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager"):
            env.user.group_ids = [(4, env.ref(xmlid).id)]
            admin.group_ids = [(4, env.ref(xmlid).id)]

        cls.journal = cls.company_data["default_journal_sale"]
        cls.journal.invoice_delivery = True
        for lang, name in (("en_US", "Store invoices"), ("ro_RO", "Facturi magazin")):
            cls.journal.with_context(lang=lang).name = name
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DC"})
        cls.client = env["res.partner"].create({"name": "Alfa Distribuție SRL", "is_company": True})
        product = env["product.product"]
        cls.paint = product.create(
            {"name": "Vopsea lavabilă 15 L", "is_storable": True, "standard_price": 80, "list_price": 120}
        )
        cls.brush = product.create(
            {"name": "Pensulă plată 50 mm", "is_storable": True, "standard_price": 6, "list_price": 10}
        )
        income_704 = env["account.account"].search(
            [("code", "=like", "704%"), ("company_ids", "in", company.ids)], order="code", limit=1
        )
        cls.delivery_service = product.create(
            {
                "name": "Transport",
                "type": "service",
                "list_price": 50,
                "property_account_income_id": income_704.id,
            }
        )
        company.inventory_valuation = "real_time"
        categ = (
            env.ref("product.product_category_goods", raise_if_not_found=False)
            or product.search([("id", "=", cls.paint.id)]).categ_id
        )
        categ.write({"property_valuation": "real_time", "property_cost_method": "standard"})
        (cls.paint | cls.brush).write({"categ_id": categ.id})

        # conturile de stoc ale categoriei: 371 Mărfuri și 607 Cheltuieli privind mărfurile
        def account(code):
            return env["account.account"].search(
                [("code", "=like", code + "%"), ("company_ids", "in", company.ids)], order="code", limit=1
            )

        stock_acc = account("371") or categ.property_stock_valuation_account_id
        categ.property_stock_valuation_account_id = stock_acc
        for lang, name in (("en_US", "Delivery Orders"), ("ro_RO", "Livrări")):
            warehouse.out_type_id.with_context(lang=lang).name = name
        quant = env["stock.quant"]
        quant._update_available_quantity(cls.paint, warehouse.lot_stock_id, 40)
        quant._update_available_quantity(cls.brush, warehouse.lot_stock_id, 200)

        today = fields.Date.context_today(env["account.move"])
        env.user.partner_id.name = "Maria Ionescu"
        # nota din chatter se stochează în limba din momentul confirmării: câte o factură per limbă
        cls.posted = {}
        for lang in ("ro_RO", "en_US"):
            invoice = cls._invoice([(cls.paint, 5, 120), (cls.brush, 20, 10), (cls.delivery_service, 1, 50)], today)
            invoice.with_context(lang=lang).action_post()
            cls.posted[lang] = invoice
        cls.draft = cls._invoice([(cls.paint, 3, 120), (cls.brush, 10, 10)], today)
        cls.too_much = cls._invoice([(cls.paint, 60, 120)], today)
        cls.client_2 = env["res.partner"].create({"name": "Beta Construct SRL", "is_company": True})
        cls.return_posted = cls._invoice(
            [(cls.paint, 3, 120), (cls.brush, -2, 10)], today - timedelta(days=1), cls.client_2
        )
        cls.return_posted.action_post()
        cls.with_return = cls._invoice([(cls.paint, 3, 120), (cls.brush, -2, 10)], today, cls.client_2)
        env.flush_all()

    @classmethod
    def _invoice(cls, lines, date, partner=None):
        return cls.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": (partner or cls.client).id,
                "journal_id": cls.journal.id,
                "invoice_date": date,
                "invoice_line_ids": [
                    Command.create({"product_id": product.id, "quantity": qty, "price_unit": price})
                    for product, qty, price in lines
                ],
            }
        )

    def _form(self, model, rec_id):
        return f"id={rec_id}&model={model}&view_type=form"

    def _shots(self, lang="ro_RO"):
        posted = self.posted[lang]
        order = self.env["sale.order"].search([("from_invoice_id", "=", posted.id)])
        return_order = self.env["sale.order"].search([("from_invoice_id", "=", self.return_posted.id)])
        return [
            {
                "url": self._form("account.journal", self.journal.id),
                "name": "01_jurnal_livrare_din_factura.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='invoice_delivery']"],
                "settle": 1500,
            },
            {
                "url": self._form("account.move", self.draft.id),
                "name": "02_factura_ciorna.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_post']"],
                "settle": 1500,
            },
            {
                "url": self._form("account.move", posted.id),
                "name": "03_factura_confirmata.png",
                "wait": ".o_form_view",
                "hide_chatter": False,
                "settle": 2500,
            },
            {
                "url": self._form("sale.order", order.id),
                "name": "04_comanda_generata.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_view_delivery']"],
                "settle": 2000,
            },
            {
                "url": self._form("stock.picking", order.picking_ids[:1].id),
                "name": "05_livrare_validata.png",
                "wait": ".o_form_view",
                "settle": 2000,
            },
            self.account_move_shot(posted, "06_nota_contabila.png"),
            {
                "url": self._form("account.move", self.with_return.id),
                "name": "07_linie_cu_retur.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_post']"],
                "settle": 1500,
            },
            {
                "url": self._form("sale.order", return_order.id),
                "name": "08_comanda_cu_retur.png",
                "wait": ".o_form_view",
                "settle": 2000,
            },
            self.account_move_shot(self.return_posted, "09_nota_retur.png"),
            {
                "url": self._form("account.move", self.too_much.id),
                "name": "10_stoc_insuficient.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_post']",
                "wait_after": ".o_form_view",
                "settle": 4500,
            },
        ]

    def test_capture_fise(self):  # RO -> folderul capturilor, pentru fișă
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots("en_US"), lang="en_US")

    def _gif_steps(self):
        menu = self.env.ref("account.menu_finance_receivables")
        return [
            {"goto": f"menu_id={menu.id}&id={self.with_return.id}&model=account.move&view_type=form"},
            {"caption": "A customer invoice lists the goods that leave the stock"},
            {"move": "div[name='partner_id']", "hold": 1500},
            {"caption": "Confirming it creates the sale order"},
            {"click": "button[name='action_post']", "wait_after": ".o_form_view", "hold": 2500},
            {"caption": "The delivery is validated in the same step"},
            {"click": "button[name='action_view_source_sale_orders']", "wait_after": ".o_form_view", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")  # pagină EN -> static/description/en/demo.gif
