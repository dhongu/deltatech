# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Analiza vânzărilor pe cotă de TVA" — generate în timpul testelor,
# pe compania „Demo Magazin SRL" în RON: în RO pentru fișă și în EN (static/description/en/)
# pentru readme/USAGE.md.
#
# Seed, pe planul de conturi RO (l10n_ro):
#   - bonul 1, nefacturat: 3 × Cafea boabe 1 kg la 69 lei, TVA 21%;
#   - bonul 2, nefacturat, cu poziția fiscală „Regimul extracomunitar": 1 × Espressor automat la
#     1.200 lei; produsul are TVA 21%, poziția fiscală îl înlocuiește cu „0% EX G" (TVA scutit);
#   - bonul 3, facturat clientului: 2 × Cafea boabe 1 kg, TVA 21%;
#   - o factură client obișnuită: 2 × Espressor automat, TVA 21%.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_sale_analysis_vat,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_analysis_vat:TestSaleAnalysisVatScreenshots \
#       --stop-after-init --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleAnalysisVatScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_sale_analysis_vat"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Magazin SRL")
        company = cls.env.company
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        (admin | env.user).tz = "Europe/Bucharest"
        for xmlid in ("point_of_sale.group_pos_manager", "account.group_account_manager"):
            group = env.ref(xmlid)
            admin.group_ids = [Command.link(group.id)]
            env.user.group_ids = [Command.link(group.id)]
        env.flush_all()

        # baza poate avea produse demo: le arhivăm, ca rapoartele să arate doar produsele fluxului
        env["product.template"].sudo().search([]).active = False

        chart = env["account.chart.template"].with_company(company)
        cls.vat = chart.ref("tvac_21")
        cls.vat_export = chart.ref("tvati_extra")
        cls.fpos_export = chart.ref("fiscal_position_template_7")
        # numele în română ale datelor din planul de conturi: limba RO se activează după
        # încărcarea planului, deci traducerile lor nu sunt garantate pe baza de test
        cls.fpos_export.with_context(lang="ro_RO").name = "Regimul extracomunitar"
        cls.vat.tax_group_id.with_context(lang="ro_RO").name = "TVA 21%"
        cls.vat_export.tax_group_id.with_context(lang="ro_RO").name = "TVA Scutit"
        # baza de test a Odoo creează copii ale taxelor („21% G (copy)"); nu țin de planul RO și
        # nu trebuie să apară în câmpul Înlocuiește al taxei de export
        copies = cls.vat_export.original_tax_ids.filtered(lambda tax: "(copy)" in tax.name)
        cls.vat_export.original_tax_ids -= copies

        def product(name, cost, price):
            return env["product.product"].create(
                {
                    "name": name,
                    "type": "consu",
                    "standard_price": cost,
                    "list_price": price,
                    "taxes_id": [Command.set(cls.vat.ids)],
                    "available_in_pos": True,
                    "company_id": company.id,
                }
            )

        cls.coffee = product("Cafea boabe 1 kg", 45.0, 69.0)
        cls.espresso = product("Espressor automat", 800.0, 1200.0)
        country_ro = env.ref("base.ro")
        cls.customer = env["res.partner"].create(
            {"name": "Cafeneaua Veche SRL", "is_company": True, "country_id": country_ro.id}
        )
        cls.customer_export = env["res.partner"].create(
            {
                "name": "Alpen Kaffee GmbH",
                "is_company": True,
                "country_id": env.ref("base.ch").id,
                "property_account_position_id": cls.fpos_export.id,
            }
        )

        invoice = env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.customer.id,
                "invoice_line_ids": [
                    Command.create({"product_id": cls.espresso.id, "quantity": 2, "price_unit": 1200.0})
                ],
            }
        )
        invoice.action_post()

        cash_journal = env["account.journal"].search([("type", "=", "cash"), ("company_id", "=", company.id)], limit=1)
        cls.cash = env["pos.payment.method"].create(
            {"name": "Numerar", "journal_id": cash_journal.id, "company_id": company.id}
        )
        cls.pos_config = env["pos.config"].create(
            {
                "name": "Magazin Centru",
                "payment_method_ids": [Command.set(cls.cash.ids)],
                "company_id": company.id,
                "fiscal_position_ids": [Command.set(cls.fpos_export.ids)],
            }
        )
        # jurnalul comenzilor casei se creează cu numele în engleză („Point of Sale")
        cls.pos_config.journal_id.name = "Casa Magazin Centru"
        # casiera care emite bonurile: apare ca Operator pe bon
        cls.cashier = (
            env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Ioana Vasile",
                    "login": "ioana.vasile",
                    "company_id": company.id,
                    "company_ids": [Command.set(company.ids)],
                    "group_ids": [Command.set(env.ref("point_of_sale.group_pos_user").ids)],
                }
            )
        )
        cls.pos_config.open_ui()
        session = cls.pos_config.current_session_id
        session.set_opening_control(0, None)

        def pos_order(prod, qty, partner=None, fiscal_position=None):
            # ca în casa de marcat: pe linie rămâne taxa produsului (tax_ids), iar poziția fiscală
            # a bonului o înlocuiește doar la calculul sumelor
            taxes = fiscal_position.map_tax(cls.vat) if fiscal_position else cls.vat
            amount = qty * prod.list_price
            amount_incl = taxes.compute_all(prod.list_price, quantity=qty)["total_included"]
            order = env["pos.order"].create(
                {
                    "session_id": session.id,
                    "partner_id": partner.id if partner else False,
                    "fiscal_position_id": fiscal_position.id if fiscal_position else False,
                    "lines": [
                        Command.create(
                            {
                                "name": prod.name,
                                "product_id": prod.id,
                                "qty": qty,
                                "price_unit": prod.list_price,
                                "price_subtotal": amount,
                                "price_subtotal_incl": amount_incl,
                                "tax_ids": [Command.set(cls.vat.ids)],
                            }
                        )
                    ],
                    "amount_total": amount_incl,
                    "amount_tax": round(amount_incl - amount, 2),
                    "amount_paid": 0.0,
                    "amount_return": 0.0,
                }
            )
            env["pos.make.payment"].with_context(active_ids=order.ids, active_id=order.id).create(
                {"amount": amount_incl, "payment_method_id": cls.cash.id}
            ).check()
            order.user_id = cls.cashier
            return order

        cls.order_coffee = pos_order(cls.coffee, 3)
        cls.order_export = pos_order(cls.espresso, 1, partner=cls.customer_export, fiscal_position=cls.fpos_export)
        cls.order_invoiced = pos_order(cls.coffee, 2, partner=cls.customer)
        cls.order_invoiced.action_pos_order_invoice()
        env.flush_all()

        # Pentru capturi, copii ale acțiunilor rapoartelor, cu pivotul grupat pe Cotă TVA.
        # Numele copiei se scrie pe ambele limbi, ca breadcrumb-ul să fie în limba capturii.
        pos_action = env.ref("point_of_sale.action_report_pos_order_all")
        cls.act_pos_pivot = pos_action.copy(
            {
                "name": pos_action.with_context(lang="en_US").name,
                "path": False,  # path-ul acțiunii e unic
                "view_mode": "pivot",
                "context": str(
                    {
                        "search_default_not_cancelled": 1,
                        "pivot_row_groupby": ["vat_tax_group_id"],
                        "pivot_column_groupby": ["invoiced"],
                        "pivot_measures": ["price_subtotal_excl", "price_total"],
                    }
                ),
            }
        )
        invoice_action = env.ref("account.action_account_invoice_report_all")
        cls.act_invoice_pivot = invoice_action.copy(
            {
                "name": invoice_action.with_context(lang="en_US").name,
                "path": False,
                "view_mode": "pivot",
                "context": str(
                    {
                        "search_default_current": 1,
                        "search_default_customer": 1,
                        "pivot_row_groupby": ["vat_tax_group_id"],
                        "pivot_column_groupby": ["is_fiscal_receipt"],
                        "pivot_measures": ["price_subtotal", "price_total"],
                    }
                ),
            }
        )

        for action_copy, original in ((cls.act_pos_pivot, pos_action), (cls.act_invoice_pivot, invoice_action)):
            action_copy.with_context(lang="ro_RO").name = original.with_context(lang="ro_RO").name

    def _url(self, action, menu_xmlid, model, res_id=None, view_type="form"):
        menu = self.env.ref(menu_xmlid)
        url = f"action={action.id}&menu_id={menu.id}&model={model}&view_type={view_type}"
        return f"{url}&id={res_id}" if res_id else url

    def _shots(self):
        return [
            {
                "url": self._url(
                    self.env.ref("account.action_tax_form"), "account.menu_finance", "account.tax", self.vat_export.id
                ),
                "name": "01_taxa_export_inlocuieste_21.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='fiscal_position_ids']", "div[name='original_tax_ids']"],
            },
            {
                "url": self._url(
                    self.env.ref("point_of_sale.action_pos_pos_form"),
                    "point_of_sale.menu_point_root",
                    "pos.order",
                    self.order_export.id,
                ),
                "name": "02_bon_pos_regim_extracomunitar.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": [
                    "div[name='fiscal_position_id']",
                    "div[name='lines'] td[name='tax_ids_after_fiscal_position']",
                ],
            },
            {
                "url": self._url(
                    self.act_pos_pivot, "point_of_sale.menu_point_root", "report.pos.order", view_type="pivot"
                ),
                "name": "03_analiza_pos_pe_cota_tva.png",
                "wait": ".o_pivot",
                "settle": 3000,
            },
            {
                "url": self._url(
                    self.act_invoice_pivot, "account.menu_finance", "account.invoice.report", view_type="pivot"
                ),
                "name": "04_analiza_facturi_pe_cota_tva.png",
                "wait": ".o_pivot",
                "settle": 3000,
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.assertEqual(self.order_export.lines.vat_tax_id, self.vat_export)
        self.assertEqual(self.order_coffee.lines.vat_tax_id, self.vat)
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
