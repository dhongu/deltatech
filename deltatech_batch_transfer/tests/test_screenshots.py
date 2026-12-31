# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Loturi de transferuri pregătite din comenzi", în RO (fișa) și EN
# (readme/USAGE.md), pe planul de conturi românesc (`setup_country("ro")`).
#
# Seed: furnizorul Agro Furnizor SRL cu două comenzi de achiziție confirmate, din ale căror recepții
# asistentul face lotul de recepție (referința AVZ 4521, cantitățile din lista de produse); clientul
# Gamma Retail SRL cu două comenzi de vânzare, din ale căror livrări se face lotul de livrare, pregătit
# de validare; clientul Delta Office SRL cu o livrare care nu e în niciun lot.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_batch_transfer,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import json
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _do_action(action, options=None, then=None):
    """JS: deschide o acțiune în locul ecranului curent; ``then`` = a doua acțiune, deschisă după ea."""
    service = "odoo.__WOWL_DEBUG__.root.env.services.action"
    js = f"{service}.doAction({json.dumps(action)}, {json.dumps(options or {'clearBreadcrumbs': True})})"
    if then:
        js += f".then(() => {service}.doAction({json.dumps(then[0])}, {json.dumps(then[1])}))"
    # fără focus în dialog: altfel textul din primul câmp apare selectat pe captură
    return js + ".then(() => new Promise((r) => setTimeout(r, 1500))).then(() => document.activeElement.blur())"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestBatchTransferScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_batch_transfer"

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
            for xmlid in (
                "sales_team.group_sale_manager",
                "purchase.group_purchase_manager",
                "stock.group_stock_manager",
                "base.group_system",
            )
        ]
        # utilizatorul testului face seed-ul, admin face capturile
        env.user.group_ids = [Command.link(group) for group in groups]
        cls.admin = env.ref("base.user_admin")
        cls.admin.write(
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
        for picking_type, names in (
            (warehouse.in_type_id, (("ro_RO", "Recepții"), ("en_US", "Receipts"))),
            (warehouse.out_type_id, (("ro_RO", "Livrări"), ("en_US", "Delivery Orders"))),
        ):
            picking_type.auto_batch = False
            for lang, name in names:
                picking_type.with_context(lang=lang).name = name

        product_vals = {"is_storable": True, "purchase_method": "purchase", "invoice_policy": "order"}
        cls.flour, cls.sugar, cls.oil = env["product.product"].create(
            [
                {"name": "Făină albă 000", "default_code": "FAI01", "standard_price": 3.2, **product_vals},
                {"name": "Zahăr tos", "default_code": "ZAH01", "standard_price": 4.1, **product_vals},
                {"name": "Ulei de floarea-soarelui", "default_code": "ULE01", "standard_price": 7.5, **product_vals},
            ]
        )
        for product in cls.flour | cls.sugar | cls.oil:
            env["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, 500.0)

        ro = env.ref("base.ro").id
        cls.supplier, cls.supplier_2, cls.customer, cls.customer_2 = env["res.partner"].create(
            [
                {"name": "Agro Furnizor SRL", "country_id": ro, "lang": "ro_RO"},
                {"name": "Beta Materiale SRL", "country_id": ro, "lang": "ro_RO"},
                {"name": "Gamma Retail SRL", "country_id": ro, "lang": "ro_RO"},
                {"name": "Delta Office SRL", "country_id": ro, "lang": "ro_RO"},
            ]
        )

        # lotul de recepție: două comenzi de achiziție ale aceluiași furnizor, sosite parțial
        cls._purchase_order("P00101", cls.supplier, [(cls.flour, 100.0), (cls.sugar, 50.0)])
        cls._purchase_order("P00102", cls.supplier, [(cls.oil, 40.0)])
        cls.batch_in = cls._prepare_batch(
            {
                "partner_id": cls.supplier.id,
                "mode": "purchase",
                "reference": "AVZ 4521",
                "set_done_qty": True,
                "line_ids": [
                    Command.create({"product_id": cls.flour.id, "quantity": 100.0}),
                    Command.create({"product_id": cls.oil.id, "quantity": 40.0}),
                ],
            }
        )

        # lotul de livrare: două comenzi ale aceluiași client, cantitățile rezervate devin efective
        cls.order_1 = cls._sale_order("S00201", cls.customer, [(cls.flour, 20.0), (cls.oil, 10.0)])
        cls.order_2 = cls._sale_order("S00202", cls.customer, [(cls.sugar, 15.0)])
        cls.batch_out = cls._prepare_batch(
            {"partner_id": cls.customer.id, "mode": "sale", "reference": "Tura dimineață", "set_done_qty": True},
            active_model="sale.order",
            active_ids=(cls.order_1 | cls.order_2).ids,
        )

        # o livrare care nu e în niciun lot, pentru butonul Add to batch
        cls.order_3 = cls._sale_order("S00203", cls.customer_2, [(cls.sugar, 8.0)])
        cls.picking_free = cls.order_3.picking_ids

        # asistentul de pe primul ecran, completat ca de operator (nu se confirmă)
        cls._purchase_order("P00103", cls.supplier_2, [(cls.sugar, 200.0)])
        cls.wizard = env["stock.prepare.batch"].create(
            {
                "partner_id": cls.supplier_2.id,
                "user_id": cls.admin.id,
                "mode": "purchase",
                "reference": "AVZ 7788",
                "set_done_qty": True,
                "line_ids": [Command.create({"product_id": cls.sugar.id, "quantity": 180.0})],
            }
        )
        env.flush_all()

    @classmethod
    def _purchase_order(cls, name, partner, lines):
        order = cls.env["purchase.order"].create(
            {
                "name": name,
                "partner_id": partner.id,
                "order_line": [
                    Command.create({"product_id": p.id, "product_qty": qty, "price_unit": p.standard_price})
                    for p, qty in lines
                ],
            }
        )
        order.button_confirm()
        return order

    @classmethod
    def _sale_order(cls, name, partner, lines):
        order = cls.env["sale.order"].create(
            {
                "name": name,
                "partner_id": partner.id,
                "user_id": cls.admin.id,
                "order_line": [Command.create({"product_id": p.id, "product_uom_qty": qty}) for p, qty in lines],
            }
        )
        order.action_confirm()
        return order

    @classmethod
    def _prepare_batch(cls, vals, **context):
        # recepțiile și livrările comenzilor (``picking_ids``, câmp calculat stocat) se scriu în bază
        # înainte de căutarea din asistent, ca într-o cerere separată din interfață
        cls.env.flush_all()
        wizard = cls.env["stock.prepare.batch"].with_context(**context).create(dict(vals, user_id=cls.admin.id))
        wizard.attach_pickings()
        batch = cls.env["stock.picking.batch"].search([("reference", "=", vals["reference"])], limit=1)
        if not batch:
            raise AssertionError(f"asistentul nu a creat lotul {vals['reference']}")
        return batch

    def _form(self, record):
        return f"id={record.id}&model={record._name}&view_type=form"

    def _shots(self):
        wizard_dialog = {
            "type": "ir.actions.act_window",
            "name": None,
            "res_model": "stock.prepare.batch",
            "res_id": self.wizard.id,
            "views": [[False, "form"]],
            "target": "new",
        }
        sale_orders = {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "views": [[False, "list"], [False, "form"]],
            "domain": [["state", "=", "sale"]],
        }
        sale_context = {
            "additionalContext": {
                "active_model": "sale.order",
                "active_ids": (self.order_1 | self.order_2).ids,
                "active_id": self.order_1.id,
            }
        }
        return [
            {
                "url": self._form(self.batch_in),
                "name": "01_asistent_pregatire_lot.png",
                "wait": ".o_form_view",
                "eval": {
                    lang: _do_action(dict(wizard_dialog, name=name), {})
                    for lang, name in (("ro_RO", "Pregătire lot"), ("en_US", "Prepare batch"))
                },
                "eval_wait": 2500,
                "highlight": [
                    ".modal div[name='partner_id']",
                    ".modal div[name='mode']",
                    ".modal div[name='line_ids']",
                    ".modal button[name='attach_pickings']",
                ],
            },
            {
                "url": self._form(self.order_1),
                "name": "02_asistent_din_comenzi_vanzare.png",
                "wait": ".o_form_view",
                "eval": {
                    lang: _do_action(
                        dict(sale_orders, name=name),
                        then=("deltatech_batch_transfer.action_prepare_batch_sale_order", sale_context),
                    )
                    for lang, name in (("ro_RO", "Comenzi de vânzare"), ("en_US", "Sales Orders"))
                },
                "eval_wait": 3000,
                "highlight": [
                    ".modal div[name='partner_id']",
                    ".modal div[name='mode']",
                    ".modal button[name='attach_pickings']",
                ],
            },
            {
                "url": self._form(self.picking_free),
                "name": "03_transfer_buton_add_to_batch.png",
                "wait": ".o_form_view button[name='add_to_batch']",
                "highlight": ["button[name='add_to_batch']"],
            },
            {
                "url": self._form(self.picking_free),
                "name": "04_dialog_add_to_batch.png",
                "wait": ".o_form_view button[name='add_to_batch']",
                "click_btn": "button[name='add_to_batch']",
                "wait_after": ".modal .o_form_view",
                "settle": 2500,
                "highlight": [".modal .modal-footer .btn-primary"],
            },
            {
                "url": self._form(self.batch_in),
                "name": "05_lot_receptie_primit.png",
                "wait": ".o_form_view div[name='direction']",
                "click_tab": {"ro_RO": "Primit", "en_US": "Received"},
                "full": True,
                "highlight": [
                    "div[name='reference']",
                    "div[name='direction']",
                    "div[name='received_move_line_ids']",
                ],
            },
            {
                "url": self._form(self.batch_out),
                "name": "06_lot_livrare_validare.png",
                "wait": ".o_form_view div[name='direction']",
                "full": True,
                "highlight": ["button[name='action_done']:visible", "div[name='picking_ids']"],
            },
            self.report_shot("deltatech_batch_transfer.delivery_batch_report", self.batch_out, "07_avize_lot_pdf.png"),
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots(), lang=lang, hide_systray=True)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")
