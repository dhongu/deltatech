# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Starea livrării", în RO (fișa) și EN (readme/USAGE.md).
#
# Seed: cinci comenzi ale agentei Maria Ionescu: S00301 ofertă neconfirmată, S00302 confirmată, cu
# livrarea pregătită parțial (6 din 10), S00303 livrată parțial (cu restanță), S00304 livrată
# integral și S00305 confirmată, cu livrarea anulată.
#
# Rulare:
#   .venv/bin/python odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_sale_picking_status,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import json
import unittest

from odoo import Command
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _do_action(action):
    """JS: deschide o acțiune în locul ecranului curent."""
    options = json.dumps({"clearBreadcrumbs": True})
    return f"odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)}, {options})"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSalePickingStatusScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_sale_picking_status"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        env = cls.env
        cls.prepare_ro_company()
        company = env.company
        groups = [
            env.ref(xmlid).id
            for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager", "base.group_system")
        ]
        # utilizatorul testului face seed-ul (apare în discuție), admin face capturile
        env.user.write({"name": "Andrei Popa", "group_ids": [Command.link(group) for group in groups]})
        cls.agent = env.ref("base.user_admin")
        cls.agent.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "name": "Maria Ionescu",
                "group_ids": [Command.link(group) for group in groups],
            }
        )

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        # depozitul companiei de test are nume tehnic (company_1_data / compa)
        warehouse.write({"name": "Depozit central", "code": "DC"})
        for lang, name in (("ro_RO", "Livrări"), ("en_US", "Delivery Orders")):
            warehouse.out_type_id.with_context(lang=lang).name = name

        cls.chair = env["product.product"].create(
            {"name": "Scaun ergonomic Nova", "is_storable": True, "list_price": 450.0, "standard_price": 300.0}
        )
        env["stock.quant"]._update_available_quantity(cls.chair, warehouse.lot_stock_id, 100.0)

        # numerele fixe: secvențele comenzilor nu se anulează la rollback
        cls.quotation = cls._sale_order("S00301", "Alfa Construct SRL", 8.0)
        cls.order_pending = cls._sale_order("S00302", "Beta Mobila SRL", 10.0)
        cls.order_partial = cls._sale_order("S00303", "Gamma Retail SRL", 5.0)
        cls.order_full = cls._sale_order("S00304", "Delta Office SRL", 4.0)
        cls.order_cancel = cls._sale_order("S00305", "Omega Design SRL", 2.0)
        for order in cls.order_pending | cls.order_partial | cls.order_cancel:
            order.action_confirm()
            cls._flush_tracking()

        cls.picking = cls.order_pending.picking_ids
        cls.picking.move_ids.quantity = 6.0
        cls._deliver(cls.order_partial, 3.0)
        cls.order_cancel.picking_ids.action_cancel()
        cls._flush_tracking()

    @classmethod
    def _flush_tracking(cls, env=None):
        """Schimbările urmărite se scriu în discuție la finalul tranzacției, în limba din ``env``."""
        (env or cls.env).flush_all()
        cls.env.cr.precommit.run()

    @classmethod
    def _sale_order(cls, name, partner_name, quantity):
        partner = cls.env["res.partner"].create(
            {"name": partner_name, "country_id": cls.env.ref("base.ro").id, "lang": "ro_RO"}
        )
        order = cls.env["sale.order"].create(
            {
                "name": name,
                "partner_id": partner.id,
                "user_id": cls.agent.id,
                "order_line": [Command.create({"product_id": cls.chair.id, "product_uom_qty": quantity})],
            }
        )
        cls._flush_tracking()
        return order

    @classmethod
    def _deliver(cls, order, quantity):
        picking = order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))
        picking.move_ids.quantity = quantity
        picking.move_ids.picked = True
        res = picking.button_validate()
        if isinstance(res, dict) and res.get("res_model") == "stock.backorder.confirmation":
            Form.from_action(order.env, res).save().process()
        cls._flush_tracking(order.env)

    def _deliver_full(self, lang):
        """S00304 livrată în două tranșe; discuția păstrează limba celui care face schimbarea."""
        order = self.order_full.with_context(lang=lang)
        order.action_confirm()
        self._flush_tracking(order.env)
        self._deliver(order, 1.0)
        self._deliver(order, 3.0)

    def _url(self, record):
        return f"id={record.id}&model={record._name}&view_type=form"

    def _list_action(self, quotations=False, **context):
        """JS pe limbă: lista de oferte sau de comenzi, cu filtrele cerute."""
        names = {
            "ro_RO": "Oferte" if quotations else "Comenzi de vânzare",
            "en_US": "Quotations" if quotations else "Sales Orders",
        }
        view = self.env.ref("sale.view_quotation_tree" if quotations else "sale.view_order_tree")
        action = {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "views": [[view.id, "list"], [False, "form"]],
            "search_view_id": [self.env.ref("sale.view_sales_order_filter").id, "search"],
            "domain": [] if quotations else [["state", "=", "sale"]],
            "context": context,
        }
        return {lang: _do_action(dict(action, name=name)) for lang, name in names.items()}

    def _list_shot(self, name, highlight, quotations=False, **context):
        return {
            "url": self._url(self.quotation),
            "name": name,
            "wait": ".o_form_view",
            "eval": self._list_action(quotations, **context),
            "eval_wait": 2500,
            "highlight": highlight,
        }

    def _shots(self):
        return [
            {
                "url": self._url(self.quotation),
                "name": "01_confirmare_comanda.png",
                "wait": ".o_form_view button[name='action_confirm']",
                "highlight": ["button[name='action_confirm']:visible"],
            },
            {
                "url": self._url(self.picking),
                "name": "02_validare_livrare.png",
                "wait": ".o_form_view button[name='button_validate']",
                "highlight": [".o_data_row td[name='quantity']", "button[name='button_validate']:visible"],
            },
            {
                "url": self._url(self.picking),
                "name": "03_livrare_restanta.png",
                "wait": ".o_form_view button[name='button_validate']",
                "click_btn": "button[name='button_validate']",
                "wait_after": ".modal",
                "settle": 2000,
                "highlight": [".modal button[name='process']"],
            },
            self._list_shot("04_lista_comenzi.png", ["td[name='delivery_status'] .badge"]),
            self._list_shot("05_lista_oferte.png", ["td[name='delivery_status'] .badge"], quotations=True),
            self._list_shot(
                "06_filtru_livrare_in_curs.png",
                [".o_searchview_facet", "td[name='delivery_status'] .badge"],
                search_default_pickings_in_progress=1,
            ),
            self._list_shot(
                "07_grupare_stare_livrare.png",
                [".o_searchview_facet"],
                search_default_delivery_status_groupby=1,
            ),
            {
                "url": self._url(self.order_full),
                "name": "08_istoric_stare_livrare.png",
                "wait": ".o-mail-Message",
                "settle": 2000,
                "hide_chatter": False,
                "highlight": [".o-mail-Message-body b"],
            },
        ]

    def test_capture_fise(self):
        self._deliver_full("ro_RO")
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self._deliver_full("en_US")
        self.capture_screenshots(self._shots(), lang="en_US", hide_systray=True)

    def _gif_steps(self):
        orders = self._list_action()["en_US"]
        in_progress = self._list_action(search_default_pickings_in_progress=1)["en_US"]
        return [
            {"goto": self._url(self.order_pending), "wait": ".o_form_view", "eval": orders, "hold": 1500},
            {"caption": "The order list shows how far each delivery is", "hold": 2200},
            {"caption": "The warehouse ships a part of order S00302"},
            {"goto": self._url(self.picking), "wait": ".o_form_view button[name='button_validate']", "hold": 1200},
            {"click": "button[name='button_validate']", "wait_after": ".modal button[name='process']", "hold": 1000},
            {"click": ".modal button[name='process']", "hold": 1800},
            {"caption": "The order is now Partially Delivered"},
            {"goto": self._url(self.order_pending), "wait": ".o_form_view", "eval": orders, "hold": 2800},
            {"caption": "One filter lists what is still to be delivered"},
            {"eval": in_progress, "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        """GIF-ul demo pentru pagina de Apps (în engleză)."""
        self._deliver_full("en_US")
        # ecran mai lat decât implicit, ca starea livrării să nu fie trunchiată în listă
        self.capture_gif(self._gif_steps(), lang="en_US", viewport=(1440, 800), scale=0.62)
