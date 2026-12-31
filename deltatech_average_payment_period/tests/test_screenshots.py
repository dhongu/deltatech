# Copyright (c) 2026-now Terrabit Solutions All Rights Reserved
#
# Capturi de ecran pentru fișa consultant „Perioada medie de plată" — generate în timpul
# testelor, în RO pentru fișă și în EN pentru readme/USAGE.md, pe planul de conturi RO.
#
# Seed: trei clienți și doi furnizori, cu facturi plătite integral:
#   - Alfa Construct: 10.000 lei + TVA plătită în 10 zile și 1.000 lei + TVA plătită în 40 de zile
#     (media ponderată 12,73 zile, media simplă 25 de zile);
#   - Beta Retail: 8.000 lei + TVA plătită în 75 de zile;
#   - Gamma Design: 5.000 lei + TVA plătită în 30 de zile;
#   - Delta Materiale (furnizor): 6.000 lei + TVA plătită în 45 de zile;
#   - Epsilon Logistic (furnizor): 1.500 lei + TVA plătită în 20 de zile.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_average_payment_period,l10n_ro_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import json
import unittest

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _do_action(action):
    """JS: deschide o acțiune în locul ecranului curent."""
    options = json.dumps({"clearBreadcrumbs": True})
    return f"odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)}, {options})"


REPORT_NAME = {"ro_RO": "Perioada medie plată", "en_US": "Average Payment Period"}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestAveragePaymentScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_average_payment_period"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("l10n_ro_doc_screenshots indisponibil; capturile fișei se sar")
        super().setUpClass()
        env = cls.env
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "name": "Maria Ionescu"})
        cls.today = fields.Date.context_today(env.user)

        ro = env.ref("base.ro").id
        partners = env["res.partner"].create(
            [
                {"name": name, "is_company": True, "country_id": ro, "lang": "ro_RO"}
                for name in (
                    "Alfa Construct SRL",
                    "Beta Retail SRL",
                    "Gamma Design SRL",
                    "Delta Materiale SRL",
                    "Epsilon Logistic SRL",
                )
            ]
        )
        cls.alfa, cls.beta, cls.gamma, cls.delta, cls.epsilon = partners
        cls.sale_tax = env["account.tax"].search(
            [("type_tax_use", "=", "sale"), ("amount", "=", 21.0), ("company_id", "=", company.id)], limit=1
        )
        cls.purchase_tax = env["account.tax"].search(
            [("type_tax_use", "=", "purchase"), ("amount", "=", 21.0), ("company_id", "=", company.id)], limit=1
        )

        cls.inv_alfa = cls._paid_invoice("out_invoice", cls.alfa, 120, 10, 10000.0, "Materiale de construcții — lot 12")
        cls._paid_invoice("out_invoice", cls.alfa, 90, 40, 1000.0, "Accesorii montaj")
        cls._paid_invoice("out_invoice", cls.beta, 150, 75, 8000.0, "Mobilier magazin — etapa 1")
        cls._paid_invoice("out_invoice", cls.gamma, 100, 30, 5000.0, "Proiect amenajare")
        cls._paid_invoice("in_invoice", cls.delta, 110, 45, 6000.0, "Ciment și adezivi")
        cls._paid_invoice("in_invoice", cls.epsilon, 80, 20, 1500.0, "Transport marfă")

        cls.action = env.ref("deltatech_average_payment_period.action_account_average_payment_report")
        cls.menu = env.ref("deltatech_average_payment_period.menu_account_average_payment_report")
        env.flush_all()
        cls.alfa_line = cls.inv_alfa.line_ids.filtered(lambda line: line.account_id.account_type == "asset_receivable")

    @classmethod
    def _paid_invoice(cls, move_type, partner, days_ago, pay_days, amount, label):
        """Factură postată cu data `azi - days_ago`, plătită integral după `pay_days` zile."""
        tax = cls.sale_tax if move_type.startswith("out") else cls.purchase_tax
        date = cls.today - relativedelta(days=days_ago)
        move = cls.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": partner.id,
                "invoice_date": date,
                # data contabilă = data facturii și la facturile furnizor (altfel e data înregistrării)
                "date": date,
                "invoice_date_due": date + relativedelta(days=30),
                "ref": f"F-{partner.name[:3].upper()}-{days_ago}" if move_type == "in_invoice" else False,
                "invoice_line_ids": [
                    Command.create({"name": label, "price_unit": amount, "tax_ids": [Command.set(tax.ids)]})
                ],
            }
        )
        move.action_post()
        cls.env["account.payment.register"].with_context(active_model="account.move", active_ids=move.ids).create(
            {"payment_date": date + relativedelta(days=pay_days)}
        )._create_payments()
        return move

    # ------------------------------------------------------------------
    def test_seed_values(self):
        """Valorile din fișă: media ponderată și media simplă pe Alfa Construct și pe clienți."""
        report = self.env["account.average.payment.report"]
        domain = [("company_id", "=", self.env.company.id)]
        rows = dict(
            report._read_group(domain + [("partner_id", "=", self.alfa.id)], ["partner_id"], ["payment_days:avg"])
        )
        self.assertAlmostEqual(rows[self.alfa], 169400 / 13310, places=2)  # 12,73 zile (grafic)
        pivot = report._read_grouping_sets(domain, [["partner_id"]], ["payment_days:avg"])[0]
        self.assertAlmostEqual(dict(pivot)[self.alfa], 169400 / 13310, places=2)  # la fel în pivot
        simple = report._read_group(domain + [("partner_id", "=", self.alfa.id)], [], ["payment_days_simple:avg"])[0][0]
        self.assertAlmostEqual(simple, 25.0)
        sale = self.env["account.journal"].search([("type", "=", "sale"), ("company_id", "=", self.env.company.id)])
        dso = report._read_group(domain + [("journal_id", "in", sale.ids)], [], ["payment_days:avg"])[0][0]
        self.assertAlmostEqual(dso, 1076900 / 29040, places=2)  # 37,08 zile
        self.assertEqual(self.alfa_line.payment_days, 10)
        self.assertEqual(self.alfa_line.full_payment_date, self.inv_alfa.invoice_date + relativedelta(days=10))

    def _report_action(self, lang, view, context, other_views=()):
        return {
            "type": "ir.actions.act_window",
            "name": REPORT_NAME[lang],
            "res_model": "account.average.payment.report",
            "views": [[False, view]] + [[False, other] for other in other_views],
            "context": context,
        }

    def _shots(self):
        base = f"action={self.action.id}&menu_id={self.menu.id}"
        return [
            {
                "url": base,
                "name": "01_pivot_parteneri.png",
                "wait": ".o_pivot",
                "eval": {
                    lang: _do_action(
                        self._report_action(
                            lang,
                            "pivot",
                            {
                                "pivot_measures": ["balance", "payment_days", "payment_days_simple"],
                                "pivot_row_groupby": ["journal_id", "partner_id"],
                            },
                        )
                    )
                    for lang in ("ro_RO", "en_US")
                },
                "eval_wait": 3500,
            },
            {
                "url": base,
                "name": "02_grafic_parteneri.png",
                "wait": ".o_pivot",
                "eval": {
                    lang: _do_action(
                        self._report_action(
                            lang,
                            "graph",
                            {
                                "graph_measure": "payment_days",
                                "graph_groupbys": ["partner_id"],
                                "graph_mode": "bar",
                            },
                        )
                    )
                    for lang in ("ro_RO", "en_US")
                },
                "eval_wait": 3500,
            },
            {
                "url": f"model=account.move.line&id={self.alfa_line.id}&view_type=form",
                "name": "03_element_jurnal.png",
                "wait": ".o_form_view",
                "highlight": [
                    "label[for^='full_payment_date']",
                    "label[for^='payment_days']",
                ],
            },
        ]

    def test_capture_fise(self):  # RO -> capturile fișei
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), lang="en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        base = f"action={self.action.id}&menu_id={self.menu.id}"
        return [
            {"goto": base, "wait": ".o_pivot"},
            {"caption": "How many days do partners really take to pay?", "hold": 1500},
            {
                "eval": _do_action(
                    self._report_action(
                        "en_US",
                        "pivot",
                        {
                            "pivot_measures": ["balance", "payment_days", "payment_days_simple"],
                            "pivot_row_groupby": ["journal_id", "partner_id"],
                            "graph_measure": "payment_days",
                            "graph_groupbys": ["partner_id"],
                        },
                        other_views=("graph",),
                    )
                ),
                "hold": 2500,
            },
            {"caption": "Customer invoices and vendor bills, side by side", "hold": 2500},
            {"caption": "Days to payment, weighted by invoice amount"},
            {"move": ".o_pivot table tbody tr:nth-child(3) td:nth-child(3)", "hold": 2500},
            {"caption": "The graph compares partners at a glance"},
            {"click": ".o_switch_view.o_graph", "wait_after": ".o_graph_renderer", "hold": 3500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # pagina de Apps a suitei deltatech e în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
