# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Capturile fișei consultant (RO) și ale readme/USAGE.md (EN), plus GIF-ul demo.

Rulare (cere o bază cu sale_stock + account, ex. date demo):

    ./odoo/odoo-bin -c odoo.conf -d <db> \
        -i deltatech_business_process_mining,sale_stock,account,deltatech_doc_screenshots \
        --test-tags=/deltatech_business_process_mining:TestProcessMiningScreenshots \
        --stop-after-init --http-port=8197 --gevent-port=8198
"""

import json
import os
import random
import unittest
from datetime import timedelta

from odoo import fields
from odoo.modules.module import get_module_path
from odoo.tests import tagged
from odoo.tools import SQL

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MODULE = "deltatech_business_process_mining"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProcessMiningScreenshots(ScreenshotCase or object):
    screenshots_module = MODULE

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        env = cls.env
        for model in ("sale.order", "stock.picking", "account.move", "account.payment.register"):
            if model not in env:
                raise unittest.SkipTest(f"Capturile cer {model} (sale_stock + account)")
        cls.prepare_ro_company(name="RO Company")
        cls._seed_process()
        cls._seed_orders()
        cls.process.action_mining_test_rules()
        cls.process.action_mining_extract()
        env.flush_all()

    # ------------------------------------------------------------------ seed
    @classmethod
    def _flush(cls):
        """Scrie modificările și rulează precommit-ul (urmărirea câmpurilor din chatter)."""
        cls.env.flush_all()
        cls.env.cr.precommit.run()

    @classmethod
    def _seed_process(cls):
        env = cls.env
        process = env["business.process"].search([("code", "=", "PM-O2C")], limit=1)
        if not process:
            path = os.path.join(get_module_path(MODULE), "processes", "mining_order_to_cash", "process.json")
            with open(path, encoding="utf-8") as fp:
                data = json.load(fp)
            project = env["business.project"].create({"name": "Analiză procese", "project_type": "local"})
            process = env["business.process.library"]._load_process(data, project=project)
        # în explorer rămâne doar procesul O2C, pe comenzile din seed
        env["business.process"].search([("case_model_id", "!=", False), ("id", "!=", process.id)]).write(
            {"case_model_id": False}
        )
        process.case_domain = "[('client_order_ref', '=like', 'DEMO-%')]"
        process.mining_auto_update = True
        cls.process = process

    @classmethod
    def _set_msg_date(cls, record, field, date):
        """Mută în timp ultimul mesaj din chatter care urmărește ``field`` pe ``record``."""
        track = (
            cls.env["mail.tracking.value"]
            .sudo()
            .search(
                [
                    ("mail_message_id.model", "=", record._name),
                    ("mail_message_id.res_id", "=", record.id),
                    ("field_id.name", "=", field),
                ],
                order="id desc",
                limit=1,
            )
        )
        if track:
            cls.env.cr.execute(SQL("UPDATE mail_message SET date = %s WHERE id = %s", date, track.mail_message_id.id))
            # extragerea citește data prin ORM: fără invalidare ar vedea data veche din cache
            track.mail_message_id.invalidate_recordset(["date"])

    @classmethod
    def _set_col(cls, records, column, date):
        cls.env.flush_all()
        cls.env.cr.execute(
            SQL(
                "UPDATE %s SET %s = %s WHERE id IN %s",
                SQL.identifier(records._table),
                SQL.identifier(column),
                date,
                tuple(records.ids),
            )
        )
        records.invalidate_recordset()

    @classmethod
    def _seed_orders(cls):
        env = cls.env
        rnd = random.Random(7)
        now = fields.Datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        stock = env.ref("stock.stock_location_stock")
        products = env["product.product"].create(
            [
                {
                    "name": f"Scaun birou {code}",
                    "default_code": f"DEMO-{code}",
                    "type": "consu",
                    "is_storable": True,
                    "list_price": 400 + 150 * index,
                }
                for index, code in enumerate("ABCD")
            ]
        )
        groups = [
            env.ref(xmlid).id
            for xmlid in ("sales_team.group_sale_salesman", "account.group_account_invoice", "stock.group_stock_user")
        ]
        users = env["res.users"].create(
            [
                {"name": name, "login": login, "group_ids": [(6, 0, groups)]}
                for login, name in (("demo_ana", "Ana Popescu"), ("demo_radu", "Radu Ionescu"))
            ]
        )
        ro = env.ref("base.ro")
        partners = env["res.partner"].create(
            [
                {"name": name, "is_company": True, "country_id": ro.id}
                for name in ("Mobila Nord SRL", "Ferma Verde SRL", "Construct Est SRL", "Agro Sud SRL")
            ]
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
        flush = cls._flush
        for index in range(40):
            user = users[index % 2]
            slow = user == users[1]
            partner = partners[index % len(partners)]
            t0 = now - timedelta(days=100 - index * 1.7, hours=rnd.randint(0, 8))
            order = env["sale.order"].create(
                {
                    "partner_id": partner.id,
                    "user_id": user.id,
                    "warehouse_id": warehouse.id,
                    "client_order_ref": f"DEMO-{index + 1:03d}",
                    "order_line": [
                        (0, 0, {"product_id": rnd.choice(products).id, "product_uom_qty": rnd.randint(1, 5)})
                    ],
                }
            )
            flush()
            cls._set_col(order, "create_date", t0)
            t = t0
            path = rnd.random()
            if path < 0.10:
                continue
            if rnd.random() < 0.7:
                order.write({"state": "sent"})
                flush()
                t += timedelta(hours=rnd.randint(2, 30))
                cls._set_msg_date(order, "state", t)
            if path < 0.16:
                order._action_cancel()
                flush()
                t += timedelta(days=rnd.randint(1, 4))
                cls._set_msg_date(order, "state", t)
                continue
            order.action_confirm()
            flush()
            t += timedelta(hours=rnd.randint(4, 90))
            cls._set_msg_date(order, "state", t)
            cls._set_col(order.picking_ids, "create_date", t)
            if 0.16 <= path < 0.22:
                # anulată după confirmare, readusă în ciornă și reconfirmată: reluare
                for step in (order._action_cancel, order.action_draft, order.action_confirm):
                    step()
                    flush()
                    t += timedelta(hours=rnd.randint(2, 20))
                    cls._set_msg_date(order, "state", t)
            # facturată și încasată fără livrare: cazul se închide cu pasul „Delivered” sărit
            undelivered = 0.85 <= path < 0.93
            for picking in order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")):
                cls._set_col(picking, "create_date", t)
                # stocul vine după confirmare: rezervarea schimbă starea și apare „Delivery Ready”
                for move in picking.move_ids:
                    env["stock.quant"]._update_available_quantity(move.product_id, stock, move.product_uom_qty)
                picking.action_assign()
                flush()
                t_ready = t + timedelta(hours=rnd.randint(1, 6))
                cls._set_msg_date(picking, "state", t_ready)
                t = t_ready
                if path < 0.30 or undelivered:
                    continue
                for move in picking.move_ids:
                    move.quantity = move.product_uom_qty
                    move.picked = True
                picking.with_context(skip_backorder=True, skip_sms=True).button_validate()
                flush()
                t = t_ready + timedelta(hours=rnd.randint(60, 240) if slow else rnd.randint(6, 48))
                cls._set_col(picking, "date_done", t)
            if path < 0.30:
                continue
            invoice = order._create_invoices()
            flush()
            t_inv = t + timedelta(hours=rnd.randint(2, 72))
            if rnd.random() < 0.2 and not undelivered:
                # factura înaintea livrării: pași paraleli, cazul rămâne conform
                t_inv = order.picking_ids.filtered(lambda p: p.state == "done")[:1].date_done - timedelta(hours=2)
            cls._set_col(invoice, "create_date", t_inv)
            t = max(t, t_inv)
            invoice.action_post()
            flush()
            t += timedelta(hours=rnd.randint(1, 30))
            cls._set_msg_date(invoice, "state", t)
            if path < 0.93:
                env["account.payment.register"].with_context(
                    active_model="account.move", active_ids=invoice.ids
                ).create({}).action_create_payments()
                flush()
                t += timedelta(days=rnd.randint(3, 25))
                cls._set_msg_date(invoice, "payment_state", t)
        flush()

    # ----------------------------------------------------------------- shots
    def _explorer_url(self):
        action = self.env.ref(f"{MODULE}.action_mining_explorer")
        menu = self.env.ref(f"{MODULE}.menu_process_mining_explorer")
        return f"action={action.id}&menu_id={menu.id}"

    def _pick_cases(self):
        """Un caz conform cu factura înaintea livrării (pași paraleli) și unul cu abateri."""
        cases = self.env["business.process.case"].search([("process_id", "=", self.process.id)], order="id")

        def invoice_first(case):
            codes = case.event_ids.sorted("sequence").transaction_id.mapped("code")
            return "O2C-ICRE" in codes and "O2C-DLVD" in codes and codes.index("O2C-ICRE") < codes.index("O2C-DLVD")

        closed_ok = cases.filtered(lambda c: c.conformant and c.state == "closed")
        case_ok = closed_ok.filtered(invoice_first)[:1] or closed_ok[:1]
        case_dev = cases.filtered(lambda c: c.dev_rework)[:1] or cases.filtered(lambda c: not c.conformant)[:1]
        return case_ok, case_dev

    def _shots(self):
        process = self.process
        case_ok, case_dev = self._pick_cases()
        menu_bp = self.env.ref("deltatech_business_process.menu_business_process_app")
        form = f"id={process.id}&model=business.process&view_type=form&menu_id={menu_bp.id}"
        transaction = self.env["business.transaction"].search([("code", "=", "O2C-CONF")], limit=1)
        rules_action = self.env.ref(f"{MODULE}.action_business_transaction_event_rule")
        rules_menu = self.env.ref(f"{MODULE}.menu_process_mining_event_rules")
        cases_action = self.env.ref(f"{MODULE}.action_business_process_case")
        cases_menu = self.env.ref(f"{MODULE}.menu_process_mining_cases")
        explorer = self._explorer_url()
        ready = ".o_bpm_explorer .nav-tabs"
        # exploratorul derulează în propriul container: îl deblocăm ca pagina întreagă să intre în captură
        unlock = (
            "document.querySelectorAll('html, body, .o_web_client, .o_action_manager, .o_action, .o_content,"
            " .o_bpm_explorer, .o_bpm_svg_wrap')"
            ".forEach(e => { e.style.height = 'auto'; e.style.maxHeight = 'none'; e.style.overflow = 'visible'; })"
        )
        pick_salesperson = (
            "(() => { const box = [...document.querySelectorAll('.o_bpm_filters > div')]"
            ".find(d => (d.querySelector('label') || {}).textContent?.trim() === 'Salesperson');"
            " const sel = box.querySelector('select');"
            " sel.value = [...sel.options].find(o => o.text.includes('Radu')).value;"
            " sel.dispatchEvent(new Event('change')); })()"
        )
        return [
            {
                "url": form,
                "name": "01_proces_configurare.png",
                "click_tab": "Process Mining",
                "highlight": [
                    "div[name='case_model_id']",
                    "div[name='case_domain']",
                    "div[name='end_transaction_ids']",
                ],
                "settle": 2000,
            },
            {
                "url": form,
                "name": "02_flux_referinta.png",
                "click_tab": "Process Mining",
                # doar tab-ul: fluxul de referință, atributele și SLA-urile încap într-un ecran
                "eval": "document.querySelectorAll('.o_form_sheet > :not(.o_notebook)')"
                ".forEach(e => { e.style.display = 'none'; });" + unlock,
                "full": True,
                "settle": 2000,
            },
            {
                "url": f"id={transaction.id}&model=business.transaction&view_type=form&menu_id={menu_bp.id}",
                "name": "03_tranzactie_reguli.png",
                "highlight": ["div[name='event_rule_ids'] .o_data_row"],
            },
            {
                "url": f"action={rules_action.id}&menu_id={rules_menu.id}",
                "name": "04_test_reguli.png",
                "wait": ".o_list_view",
                "highlight": ["td[name='test_count']"],
            },
            {
                "url": form,
                "name": "05_extragere.png",
                "click_tab": "Process Mining",
                "highlight": [
                    "button[name='action_mining_extract']",
                    "div.oe_button_box",
                    "div[name='mining_log']",
                    "div[name='mining_auto_update']",
                ],
                "settle": 2000,
            },
            {
                "url": f"action={cases_action.id}&menu_id={cases_menu.id}",
                "name": "06_cazuri.png",
                "wait": ".o_list_view",
            },
            {
                "url": f"id={case_ok.id}&model=business.process.case&view_type=form&menu_id={cases_menu.id}",
                "name": "07_caz_evenimente.png",
                "click_tab": "Events",
                "highlight": ["button[name='action_open_record']"],
                "full": True,
            },
            {
                "url": f"id={case_dev.id}&model=business.process.case&view_type=form&menu_id={cases_menu.id}",
                "name": "08_caz_abateri.png",
                "click_tab": {"ro_RO": "Abateri", "en_US": "Deviations"},
                "full": True,
            },
            {
                "url": explorer,
                "name": "09_explorer_harta.png",
                "wait": ".o_bpm_map svg",
                "eval": unlock,
                "full": True,
                "settle": 2500,
            },
            {
                "url": explorer,
                "name": "10_explorer_variante.png",
                "wait": ready,
                "click_tab": {"ro_RO": "Variante", "en_US": "Variants"},
                "settle": 2000,
            },
            {
                "url": explorer,
                "name": "11_explorer_varianta_filtru.png",
                "wait": ready,
                "click_tab": {"ro_RO": "Variante", "en_US": "Variants"},
                "eval": "setTimeout(() => { document.querySelector('.o_bpm_explorer table tbody tr').click();"
                " document.activeElement.blur(); }, 500)",
                "eval_wait": 2500,
                "settle": 2000,
            },
            {
                "url": explorer,
                "name": "12_explorer_blocaje.png",
                "wait": ready,
                "click_tab": {"ro_RO": "Blocaje", "en_US": "Bottlenecks"},
                "settle": 2000,
            },
            {
                "url": explorer,
                "name": "13_explorer_conformitate.png",
                "wait": ready,
                "click_tab": {"ro_RO": "Conformitate", "en_US": "Conformance"},
                "settle": 2000,
            },
            {
                "url": explorer,
                "name": "14_explorer_sla.png",
                "wait": ready,
                "click_tab": "SLA",
                "settle": 2000,
            },
            {
                "url": explorer,
                "name": "15_explorer_tendinta.png",
                "wait": ready,
                "click_tab": {"ro_RO": "Tendință", "en_US": "Trend"},
                "settle": 2500,
            },
            {
                "url": explorer,
                "name": "16_explorer_filtre.png",
                "wait": ".o_bpm_map svg",
                "eval": pick_salesperson,
                "eval_wait": 2500,
                "highlight": [".o_bpm_filters"],
                "settle": 2000,
            },
            {
                "url": explorer,
                "name": "17_cazuri_din_explorer.png",
                "wait": ready,
                "click_tab": {"ro_RO": "Conformitate", "en_US": "Conformance"},
                "eval": "setTimeout(() => document.querySelector('.o_bpm_explorer .col-lg-7 tr.o_bpm_click').click(), 500)",
                "eval_wait": 3000,
                "settle": 2000,
            },
        ]

    def _extract(self, lang):
        """Extragerea în limba capturii: jurnalul extragerii se scrie în limba utilizatorului."""
        self.process.with_context(lang=lang).action_mining_extract()
        self.env.flush_all()

    def test_capture_fise(self):
        self._extract("ro_RO")
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self._extract("en_US")
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        tab = "a.nav-link:has-text('{}')"
        return [
            {"goto": self._explorer_url(), "wait": ".o_bpm_map svg"},
            {"caption": "Odoo history becomes a live process map", "hold": 2500},
            {"caption": "Each path the orders really took is a variant", "click": tab.format("Variants")},
            {"click": ".o_bpm_explorer table tbody tr", "wait_after": ".o_bpm_map svg", "hold": 2200},
            # filtrul pe variantă rămâne activ pe toate tab-urile: îl scoatem înainte de blocaje
            {"caption": "", "click": ".o_bpm_filters button.btn-link", "wait_after": ".o_bpm_map svg", "hold": 600},
            {"caption": "Bottlenecks rank the transitions by waiting time", "click": tab.format("Bottlenecks")},
            {"hold": 2200},
            {"caption": "The top driver names what slows them down", "hold": 1800},
            {"caption": "Conformance checks every case against the flow", "click": tab.format("Conformance")},
            {"hold": 2200},
            {"caption": "SLA breaches are counted and listed by case", "click": tab.format("SLA")},
            {"hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
