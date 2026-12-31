# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Blocarea livrării seturilor incomplete" — generate în timpul
# testelor, pe compania „Demo Mobilier SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează setul „Set grădină Relax" (listă de materiale de tip Kit: 1 masă + 4 scaune, cu
# restricția bifată) și trei comenzi de vânzare confirmate:
# - S1, 2 seturi, livrare cu 2 mese și doar 6 scaune pregătite (validarea e refuzată);
# - S2, 2 seturi, livrare cu 1 masă și 4 scaune (un set complet, se validează cu restanță);
# - S3, 2 seturi, livrare deja validată cu un set complet și restanța pentru al doilea.
#
# Rulare (sale_management activează meniul Vânzări din capturi):
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_mrp_set_delivery,sale_management,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_mrp_set_delivery:TestSetDeliveryScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSetDeliveryScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_mrp_set_delivery"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Mobilier SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [
            Command.link(env.ref("stock.group_stock_manager").id),
            Command.link(env.ref("mrp.group_mrp_manager").id),
            Command.link(env.ref("sales_team.group_sale_manager").id),
        ]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        warehouse.out_type_id.with_context(lang="en_US").name = "Delivery Orders"
        warehouse.out_type_id.with_context(lang="ro_RO").name = "Comenzi de livrare"
        stock = warehouse.lot_stock_id

        def product(name, code, qty=0, storable=True):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": storable, "list_price": 100}
            )
            if qty:
                env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        cls.table = product("Masă grădină 90 cm", "MG-90", 10)
        cls.chair = product("Scaun pliant grădină", "SP-01", 30)
        cls.kit = product("Set grădină Relax", "SET-RLX", storable=False)
        # comanda în RON, cu TVA 21%: planul de conturi al bazei de capturi poate fi cel generic
        vat_group = env["account.tax.group"].create({"name": "TVA 21%", "company_id": company.id})
        vat = env["account.tax"].create(
            {
                "name": "TVA 21%",
                "amount": 21,
                "type_tax_use": "sale",
                "company_id": company.id,
                "tax_group_id": vat_group.id,
            }
        )
        cls.kit.write({"list_price": 1200, "taxes_id": [Command.set(vat.ids)]})
        pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": company.currency_id.id, "company_id": company.id}
        )
        cls.bom = env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.kit.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "phantom",
                "restrict_incomplete_delivery": True,
                "company_id": company.id,
                "bom_line_ids": [
                    Command.create({"product_id": cls.table.id, "product_qty": 1}),
                    Command.create({"product_id": cls.chair.id, "product_qty": 4}),
                ],
            }
        )

        # în 20.0 is_company e calculat (entitate comercială + CUI): firma se marchează prin CUI
        customer = env["res.partner"].create(
            {
                "name": "Pensiunea Valea Verde SRL",
                "vat": "RO18547290",
                "country_id": env.ref("base.ro").id,
                "city": "Sibiu",
                "lang": "ro_RO",
            }
        )

        def sale(table_qty, chair_qty):
            order = env["sale.order"].create(
                {
                    "partner_id": customer.id,
                    "pricelist_id": pricelist.id,
                    "order_line": [Command.create({"product_id": cls.kit.id, "product_uom_qty": 2})],
                }
            )
            order.action_confirm()
            picking = order.picking_ids
            for move in picking.move_ids:
                move.quantity = table_qty if move.product_id == cls.table else chair_qty
                move.picked = True
            return order, picking

        # 2 seturi comandate, dar la pregătire s-au găsit doar 6 scaune: setul al doilea e incomplet
        cls.order, cls.bad_picking = sale(2, 6)
        # un set complet, restul rămâne pe o restanță
        cls.order_ok, cls.ok_picking = sale(1, 4)
        # aceeași situație, deja validată: transferul efectuat și restanța lui
        cls.order_done, cls.done_picking = sale(1, 4)
        res = cls.done_picking.button_validate()
        wizard = env[res["res_model"]].with_context(**res["context"]).create({})
        wizard.process()
        env.flush_all()

    def _url(self, record, action_xmlid, menu_xmlid):
        action = self.env.ref(action_xmlid)
        menu = self.env.ref(menu_xmlid)
        return f"action={action.id}&menu_id={menu.id}&model={record._name}&view_type=form&id={record.id}"

    def _picking_url(self, picking):
        return self._url(picking, "stock.action_picking_tree_outgoing", "stock.out_picking")

    def _shots(self):
        return [
            {
                "url": self._url(self.bom, "mrp.mrp_bom_form_action", "mrp.menu_mrp_bom_form_action"),
                "name": "01_lista_materiale_kit.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": ["div[name='type']", "div[name='restrict_incomplete_delivery']"],
            },
            {
                "url": self._url(self.order, "sale.action_orders", "sale.menu_sale_order"),
                "name": "02_comanda_vanzare_set.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["button[name='action_view_delivery']"],
            },
            {
                "url": self._picking_url(self.bad_picking),
                "name": "03_livrare_componente.png",
                "wait": ".o_form_view",
                "highlight": [
                    "button[name='button_validate']",
                    "div[name='move_ids'] td[name='quantity']",
                ],
            },
            {
                "url": self._picking_url(self.bad_picking),
                "name": "04_validare_refuzata.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_validate']",
                "wait_after": ".o_form_view",
                "settle": 4000,
            },
            {
                "url": self._picking_url(self.ok_picking),
                "name": "05_set_complet_restanta.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_validate']",
                "wait_after": ".modal button[name='process']",
                "settle": 2500,
                "highlight": [".modal button[name='process']"],
            },
            {
                "url": self._picking_url(self.done_picking),
                "name": "06_livrare_efectuata.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='move_ids'] td[name='quantity']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._picking_url(self.bad_picking), "wait": ".o_form_view", "timeout": 60000},
            {
                "caption": "Two garden sets ordered, only six chairs packed",
                "move": "div[name='move_ids']",
                "hold": 2500,
            },
            {"caption": "Validation checks every kit in the delivery", "click": "button[name='button_validate']"},
            {"wait": ".modal .modal-body", "hold": 600},
            {"caption": "An incomplete set cannot leave the warehouse", "move": ".modal .modal-body", "hold": 2800},
            {"click": ".modal .o-default-button, .modal footer .btn-primary", "hold": 600},
            {"goto": self._picking_url(self.ok_picking), "wait": ".o_form_view"},
            {"caption": "One complete set: a table and four chairs", "move": "div[name='move_ids']", "hold": 2200},
            {"click": "button[name='button_validate']", "wait_after": ".modal button[name='process']", "hold": 600},
            {"caption": "It ships, the second set waits in a backorder", "move": ".modal button[name='process']"},
            {"click": ".modal button[name='process']", "wait_after": ".o_form_view:not(:has(.modal))", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
