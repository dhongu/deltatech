# Copyright (c) 2026-now Terrabit Solutions All Rights Reserved
#
# Capturi de ecran pentru fișa consultant „Prognoza încasărilor și plăților" — generate în
# timpul testelor, în RO pentru fișă și în EN pentru readme/USAGE.md, pe planul de conturi RO.
#
# Seed: trei clienți și doi furnizori. Istoric de plată în ultimele 365 de zile: Alfa Construct
# plătește în 10 zile, Beta Retail în 75 de zile, Delta Materiale (furnizor) în 20 de zile; Gamma
# Design și Epsilon Logistic nu au istoric. Facturile deschise au scadența în următoarele 60 de
# zile; prognoza manuală merge până azi + 30 de zile, iar o rulare programată pe 60 de zile arată
# cum se schimbă suma prognozată pe un orizont mai lung.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_payment_forecast,l10n_ro_doc_screenshots \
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


def _do_action(action, clear=False):
    """JS: deschide o acțiune peste ecranul curent."""
    options = json.dumps({"clearBreadcrumbs": clear})
    return f"odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)}, {options})"


def _per_lang(build):
    """Aceeași valoare construită o dată pentru fiecare limbă a capturilor."""
    return {"ro_RO": build("ro_RO"), "en_US": build("en_US")}


REPORT_NAME = {"ro_RO": "Raport forecast", "en_US": "Payment Forecast Report"}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPaymentForecastScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_payment_forecast"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("l10n_ro_doc_screenshots indisponibil; capturile fișei se sar")
        super().setUpClass()
        env = cls.env
        group = env.ref("deltatech_payment_forecast.payment_forecast_manager")
        env.user.group_ids = [Command.link(group.id)]
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "name": "Maria Ionescu",
                "group_ids": [Command.link(group.id)],
            }
        )
        cls.today = fields.Date.context_today(env.user)
        cls.date_to = cls.today + relativedelta(days=30)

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

        # Istoricul de plată (facturi reconciliate integral în ultimele 365 de zile).
        cls._paid(cls._invoice("out_invoice", cls.alfa, 200, 30, 4000.0), 190)
        cls._paid(cls._invoice("out_invoice", cls.beta, 250, 30, 6000.0), 175)
        cls._paid(cls._invoice("in_invoice", cls.delta, 150, 30, 3000.0), 130)

        # Facturile deschise, cu scadența până la orizontul de 60 de zile.
        cls.inv_alfa = cls._invoice("out_invoice", cls.alfa, 5, -10, 10000.0, "Materiale de construcții — lot 12")
        cls._invoice("out_refund", cls.alfa, 3, -10, 1000.0, "Retur materiale — lot 12")
        cls.inv_alfa_late = cls._invoice("out_invoice", cls.alfa, 2, -60, 2500.0, "Materiale de construcții — lot 13")
        cls.inv_beta = cls._invoice("out_invoice", cls.beta, 20, -10, 8000.0, "Mobilier magazin — etapa 1")
        cls.inv_gamma = cls._invoice("out_invoice", cls.gamma, 40, 10, 5000.0, "Proiect amenajare")
        cls._paid(cls.inv_gamma, 15, amount=2000.0)
        cls._invoice("in_invoice", cls.delta, 10, -20, 6000.0, "Ciment și adezivi")
        cls._invoice("in_invoice", cls.epsilon, 30, 0, 1500.0, "Transport marfă — luna trecută")

        cls.act_report = env.ref("deltatech_payment_forecast.action_payment_forecats_report")
        cls.act_wizard = env.ref("deltatech_payment_forecast.action_payment_forecats_wizard")
        cls.menu = env.ref("deltatech_payment_forecast.menu_payment_forecast_report")
        env.flush_all()

    # ------------------------------------------------------------------
    @classmethod
    def _invoice(cls, move_type, partner, days_ago, due_days_ago, amount, label="Marfă"):
        """Factură postată cu data `azi - days_ago` și scadența `azi - due_days_ago`."""
        tax = cls.sale_tax if move_type.startswith("out") else cls.purchase_tax
        move = cls.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": partner.id,
                "invoice_date": cls.today - relativedelta(days=days_ago),
                # data contabilă = data facturii și la facturile furnizor (altfel e data înregistrării)
                "date": cls.today - relativedelta(days=days_ago),
                "invoice_date_due": cls.today - relativedelta(days=due_days_ago),
                "invoice_line_ids": [
                    Command.create({"name": label, "price_unit": amount, "tax_ids": [Command.set(tax.ids)]})
                ],
            }
        )
        move.action_post()
        return move

    @classmethod
    def _paid(cls, move, days_ago, amount=None):
        vals = {"payment_date": cls.today - relativedelta(days=days_ago)}
        if amount:
            vals["amount"] = amount
        cls.env["account.payment.register"].with_context(active_model="account.move", active_ids=move.ids).create(
            vals
        )._create_payments()

    def _compute_forecasts(self):
        # rularea programată pe 60 de zile, apoi rularea manuală din fereastră, până la azi + 30
        self.env["payment.forecast.wizard"].get_forecast_cron(60)
        wizard = self.env["payment.forecast.wizard"].create(
            {"date_to": self.date_to, "company_id": self.env.company.id}
        )
        wizard.get_forecast_lines()
        lines = self.env["payment.forecast"].search([("company_id", "=", self.env.company.id), ("days", "=", "Custom")])
        beta = lines.filtered(lambda line: line.move_id == self.inv_beta)
        self.assertEqual(beta.payment_amount_forecasted, 0.0)
        self.assertFalse(lines.filtered(lambda line: line.move_id == self.inv_alfa_late))
        self.env.flush_all()
        return beta

    # ------------------------------------------------------------------
    def _open_wizard(self):
        """JS: acțiunea reală a ferestrei (titlul tradus vine de pe server), cu data de sfârșit."""
        context = {"default_date_to": fields.Date.to_string(self.date_to)}
        return (
            "odoo.__WOWL_DEBUG__.root.env.services.action.doAction("
            f"{json.dumps(self.act_wizard.id)}, {json.dumps({'additionalContext': context})})"
        )

    def _report_action(self, lang, view, context):
        return {
            "type": "ir.actions.act_window",
            "name": REPORT_NAME[lang],
            "res_model": "payment.forecast",
            "views": [[False, view]],
            "context": context,
        }

    def _shots_before(self):
        return [
            {
                "url": f"action={self.act_report.id}&menu_id={self.menu.id}",
                "name": "01_generare_forecast.png",
                "wait": ".o_list_view, .o_view_nocontent",
                "eval": self._open_wizard(),
                "eval_wait": 2500,
                "highlight": ["div[name='date_to']", ".modal-footer button[name='get_forecast_lines']"],
            }
        ]

    def _shots_after(self, beta_line):
        open_custom = (
            "setTimeout(() => [...document.querySelectorAll('.o_group_header')]"
            ".find((row) => row.textContent.includes('Custom'))?.click(), 1500)"
        )
        return [
            {
                "url": f"action={self.act_report.id}&menu_id={self.menu.id}",
                "name": "02_raport_lista.png",
                "wait": ".o_list_view",
                "eval": _per_lang(
                    lambda lang: _do_action(
                        self._report_action(lang, "list", {"group_by": ["days"]}),
                        clear=True,
                    )
                    + ";"
                    + open_custom
                ),
                "eval_wait": 3500,
            },
            {
                "url": f"action={self.act_report.id}&menu_id={self.menu.id}&id={beta_line.id}&view_type=form",
                "name": "03_detaliu_linie.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='move_amount_residual']", "div[name='payment_amount_forecasted']"],
            },
            {
                "url": f"action={self.act_report.id}&menu_id={self.menu.id}",
                "name": "04_pivot_prognoza.png",
                "wait": ".o_list_view, .o_view_nocontent",
                "eval": _per_lang(
                    lambda lang: _do_action(
                        self._report_action(
                            lang,
                            "pivot",
                            {
                                "pivot_measures": ["move_amount_residual", "payment_amount_forecasted"],
                                "pivot_row_groupby": ["move_type", "partner_id"],
                                "pivot_column_groupby": ["days"],
                            },
                        ),
                        clear=True,
                    )
                ),
                "eval_wait": 3500,
            },
            {
                "url": f"action={self.act_report.id}&menu_id={self.menu.id}",
                "name": "05_grafic_prognoza.png",
                "wait": ".o_list_view, .o_view_nocontent",
                "eval": _per_lang(
                    lambda lang: _do_action(
                        self._report_action(
                            lang,
                            "graph",
                            {
                                "graph_measure": "payment_amount_forecasted",
                                "graph_groupbys": ["partner_id", "days"],
                                "graph_mode": "bar",
                                "graph_stacked": False,
                            },
                        ),
                        clear=True,
                    )
                ),
                "eval_wait": 3500,
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots_before(), lang=lang)
        beta_line = self._compute_forecasts()
        self.capture_screenshots(self._shots_after(beta_line), lang=lang)

    def test_capture_fise(self):  # RO -> capturile fișei
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        # În Odoo 20 data e direct un câmp de text; la click se deschide calendarul și se tastează data.
        date_to = self.date_to.strftime("%m/%d/%Y")
        return [
            {"goto": f"action={self.act_report.id}&menu_id={self.menu.id}", "wait": ".o_list_view, .o_view_nocontent"},
            {"caption": "When will open invoices really be paid?", "hold": 1200},
            {"click": ".o_menu_sections button:has-text('Reporting')", "wait_after": ".dropdown-menu"},
            {"click": ".dropdown-item:has-text('Generate payment forecast')", "wait_after": ".modal .o_form_view"},
            {"caption": "Pick the end date of the forecast"},
            {"click": "div[name='date_to'] input", "wait_after": ".o_datetime_picker"},
            {"type": date_to, "into": "div[name='date_to'] input", "clear": True},
            {"press": "Enter", "hold": 600},
            {"caption": "The forecast reads each partner's payment habits"},
            {"click": ".modal-footer button[name='get_forecast_lines']", "hold": 1500},
            {
                "goto": f"action={self.act_report.id}&menu_id={self.menu.id}",
                "wait": ".o_data_row",
                "caption": "One line per open invoice due by that date",
                "hold": 2000,
            },
            {"caption": "Beta Retail pays in 75 days: nothing expected yet"},
            {"click": ".o_data_row:has-text('Beta Retail')", "wait_after": ".o_form_view", "hold": 600},
            {"move": "div[name='payment_amount_forecasted']", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # pagina de Apps a suitei deltatech e în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
