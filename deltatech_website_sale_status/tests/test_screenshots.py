# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Etapa comenzii de vânzare în eCommerce" — generate în timpul
# testelor, pe compania „Demo Magazin SRL": în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează comenzi în fiecare etapă (în procesare, de livrat, în așteptare, în livrare, livrată,
# anulată, plasată pe website) și un client de portal, cu etapa detaliată activată.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_website_sale_status,deltatech_doc_screenshots \
#       --test-tags=/deltatech_website_sale_status:TestSaleStatusScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

SCROLL_TO_SETTING = """async () => {
    const el = document.querySelector("[name='sale_detailed_stage']");
    if (el) { el.scrollIntoView({block: 'center'}); }
    await new Promise((r) => setTimeout(r, 800));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleStatusScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_website_sale_status"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        groups = ["sales_team.group_sale_manager", "stock.group_stock_manager"]
        admin.group_ids = [Command.link(env.ref(xmlid).id) for xmlid in groups]
        env["ir.config_parameter"].sudo().set_param("deltatech_website_sale_status.detailed_stage", "True")

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse = warehouse
        # fără comenzile demo, ca listele să arate doar comenzile seedate
        demo_orders = env["sale.order"].sudo().search([])
        demo_orders.filtered(lambda o: o.state in ("sale", "done", "sent"))._action_cancel()
        demo_orders.with_context(force_delete=True).unlink()
        website = env["website"].search([], limit=1) or env["website"].create({"name": "Magazin"})

        pricelist = env["product.pricelist"].create(
            {"name": "Listă standard", "currency_id": company.currency_id.id, "company_id": company.id}
        )
        # portalul în română: limba românească activă pe website
        ro_lang = env["res.lang"].with_context(active_test=False).search([("code", "=", "ro_RO")], limit=1)
        ro_lang.active = True
        website.language_ids = [Command.link(ro_lang.id)]

        def product(name, code, price):
            return env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    "taxes_id": [Command.clear()],
                    "list_price": price,
                }
            )

        in_stock = product("Cană ceramică", "CN-100", 35.0)
        in_stock_2 = product("Set farfurii", "SF-200", 120.0)
        no_stock = product("Lampă de birou", "LB-300", 210.0)
        for prod in (in_stock, in_stock_2):
            env["stock.quant"]._update_available_quantity(prod, warehouse.lot_stock_id, 50)

        portal_group = env.ref("base.group_portal")
        cls.portal_user = (
            env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Ioana Marinescu",
                    "login": "client_ws",
                    "password": "client_ws",
                    "company_id": company.id,
                    "company_ids": [Command.set(company.ids)],
                    "group_ids": [Command.set(portal_group.ids)],
                }
            )
        )
        portal_partner = cls.portal_user.partner_id
        portal_partner.phone = "0722 111 222"

        def customer(name, phone):
            return env["res.partner"].create({"name": name, "phone": phone})

        def order(partner, product_rec, qty, **vals):
            values = {
                "partner_id": partner.id,
                "company_id": company.id,
                "warehouse_id": warehouse.id,
                "pricelist_id": pricelist.id,
                "order_line": [Command.create({"product_id": product_rec.id, "product_uom_qty": qty})],
            }
            values.update(vals)
            return env["sale.order"].create(values)

        # în procesare: ofertă creată de echipa de vânzări
        cls.order_process = order(customer("Mihai Dumitrescu", "0723 456 789"), in_stock, 2)
        # plasată pe website: oferta trimisă clientului
        cls.order_placed = order(customer("Elena Radu", "0744 321 654"), in_stock_2, 1, website_id=website.id)
        cls.order_placed.action_quotation_sent()
        # de livrat: confirmată, marfa e în stoc
        cls.order_deliver = order(portal_partner, in_stock, 3)
        cls.order_deliver.action_confirm()
        # în așteptare: confirmată, produsul nu e în stoc
        cls.order_waiting = order(portal_partner, no_stock, 4)
        cls.order_waiting.action_confirm()
        # în livrare: livrată, coletul e la curier
        cls.order_transit = order(customer("Andrei Stoica", "0745 987 654"), in_stock_2, 2)
        cls.order_transit.action_confirm()
        cls._validate(cls.order_transit)
        cls.order_transit.picking_ids.write({"delivery_state": "in_transit"})
        # livrată: colet predat clientului
        cls.order_done = order(portal_partner, in_stock_2, 1)
        cls.order_done.action_confirm()
        cls._validate(cls.order_done)
        cls.order_done.picking_ids.write({"delivery_state": "delivered"})
        # anulată
        cls.order_cancel = order(portal_partner, in_stock, 1)
        cls.order_cancel.action_confirm()
        cls.order_cancel._action_cancel()
        # comandă confirmată pe website, neachitată (meniul Comenzi neplătite)
        cls.order_unpaid = order(customer("Carmen Ilie", "0766 222 333"), in_stock, 5, website_id=website.id)
        cls.order_unpaid.action_confirm()

    @classmethod
    def _validate(cls, sale_order):
        picking = sale_order.picking_ids
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
        picking.move_ids.picked = True
        picking.with_context(skip_backorder=True, skip_sms=True).button_validate()

    def _shots(self):
        orders = self.env.ref("sale.action_orders")
        unpaid = self.env.ref("website_sale.action_view_unpaid_quotation_tree")
        settings = self.env.ref("sale.action_sale_config_settings")
        return [
            {
                "url": f"action={settings.id}&model=res.config.settings&view_type=form",
                "name": "01_setari_etapa_detaliata.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": SCROLL_TO_SETTING,
                "highlight": "[name='sale_detailed_stage']",
                "settle": 2000,
            },
            {
                "url": f"action={orders.id}&view_type=list",
                "name": "02_lista_comenzi.png",
                "wait": ".o_list_view",
            },
            {
                "url": f"action={orders.id}&view_type=list",
                "name": "03_filtre_etapa.png",
                "wait": ".o_list_view",
                "click_btn": ".o_searchview_dropdown_toggler",
                "wait_after": ".o_search_bar_menu, .o-dropdown--menu",
                "highlight": {
                    "ro_RO": [
                        ".o-dropdown-item:has-text('Plasată')",
                        ".o-dropdown-item:has-text('În procesare')",
                        ".o-dropdown-item:has-text('De livrat')",
                    ],
                    "en_US": [
                        ".o-dropdown-item:has-text('Placed')",
                        ".o-dropdown-item:has-text('In process')",
                        ".o-dropdown-item:has-text('To Be Delivery')",
                    ],
                },
                "settle": 1500,
            },
            {
                "url": f"id={self.order_deliver.id}&model=sale.order&view_type=form",
                "name": "04_comanda_etapa.png",
                "hide_fields": ["note"],
                "wait": ".o_form_view",
                "highlight": "div[name='stage']",
            },
            {
                "url": f"action={unpaid.id}&view_type=list",
                "name": "05_comenzi_neplatite.png",
                "wait": ".o_list_view",
            },
            {
                "path": {"ro_RO": "/ro/my/orders", "en_US": "/my/orders"},
                "name": "06_portal_comenzi.png",
                "wait": "table",
                "eval": "() => document.querySelectorAll('footer, #footer').forEach((e) => e.remove())",
            },
        ]

    def _capture(self, lang):
        shots = self._shots()
        backend = [s for s in shots if not s.get("path")]
        portal = [s for s in shots if s.get("path")]
        self.capture_screenshots(backend, lang=lang)
        # clientul de portal vede aceleași comenzi, cu etapa ca insignă
        self.capture_screenshots(portal, login="client_ws", lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    def _gif_steps(self):
        orders = self.env.ref("sale.action_orders")
        menu = self.env.ref("sale.sale_menu_root")
        return [
            {"goto": f"action={orders.id}&menu_id={menu.id}&view_type=list"},
            {"caption": {"ro_RO": "Fiecare comandă are o etapă proprie", "en_US": "Each order has its own stage"}},
            {"move": "th[data-name='stage']", "hold": 1500},
            {"caption": {"ro_RO": "Marfa din stoc: de livrat", "en_US": "Goods in stock: to be delivered"}},
            {"click": f".o_data_row:has-text('{self.order_deliver.name}') td[name='name']", "hold": 2000},
            {
                "caption": {
                    "ro_RO": "Etapa apare și pe formularul comenzii",
                    "en_US": "The stage shows on the order form too",
                }
            },
            {"move": "div[name='stage']", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
