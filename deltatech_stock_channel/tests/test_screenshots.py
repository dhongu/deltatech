# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots of the consultant sheet (RO, static/description/) and of readme/USAGE.md (EN,
# static/description/en/).
#
# Run (on a database with the Romanian chart of accounts):
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_stock_channel,deltatech_doc_screenshots \
#       --test-tags=/deltatech_stock_channel:TestStockChannelScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _js(body):
    return (
        "async () => { const sleep = (ms) => new Promise((r) => setTimeout(r, ms));"
        "const waitFor = async (sel) => { for (let i = 0; i < 50; i++) {"
        " const el = document.querySelector(sel); if (el) { return el; } await sleep(200); } return null; };"
        + body
        + "}"
    )


@tagged("-at_install", "post_install", "fise_screenshots")
class TestStockChannelScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_stock_channel"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots is not available")
        super().setUpClass()
        company = cls.prepare_ro_company()
        admin = cls.env.ref("base.user_admin")
        admin.write({"group_ids": [Command.link(cls.env.ref("stock.group_stock_multi_locations").id)]})
        env = cls.env(user=admin, context=dict(cls.env.context, lang="ro_RO"))
        company.stock_reservation_lock = "channel"
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        stock = warehouse.lot_stock_id

        def location(name):
            return env["stock.location"].create(
                {"name": name, "location_id": stock.id, "usage": "internal", "company_id": company.id}
            )

        cls.rack, cls.reserve, cls.shop = location("Raft online"), location("Rezerva"), location("Magazin")

        def channel(name, *lines, **values):
            return env["stock.channel"].create(
                {
                    "name": name,
                    "company_id": company.id,
                    "line_ids": [
                        Command.create({"location_id": loc.id, "exclusive": exclusive, "sequence": index})
                        for index, (loc, exclusive) in enumerate(lines)
                    ],
                    **values,
                }
            )

        cls.online = channel("Magazin online", (cls.rack, True), (cls.reserve, False), block_sale=True)
        cls.retail = channel("Magazin fizic", (cls.shop, True))
        cls.team = env["crm.team"].create(
            {"name": "Vânzări online", "company_id": company.id, "stock_channel_id": cls.online.id}
        )
        pump, drill = env["product.product"].create(
            [
                {"name": "Pompă submersibilă 750 W", "list_price": 420, "is_storable": True, "taxes_id": False},
                {"name": "Bormașină cu acumulator 18 V", "list_price": 389, "is_storable": True, "taxes_id": False},
            ]
        )
        for product, loc, quantity in (
            (pump, cls.rack, 3),
            (pump, cls.reserve, 5),
            (pump, cls.shop, 20),
            (drill, cls.rack, 2),
            (drill, cls.shop, 15),
        ):
            env["stock.quant"]._update_available_quantity(product, loc, quantity)
        ana = env["res.partner"].create({"name": "Ana Popescu", "email": "ana.popescu@example.ro"})
        dan = env["res.partner"].create({"name": "Dan Moldovan", "email": "dan.moldovan@example.ro"})

        def order(partner, *lines):
            return env["sale.order"].create(
                {
                    "partner_id": partner.id,
                    "company_id": company.id,
                    "warehouse_id": warehouse.id,
                    "team_id": cls.team.id,
                    "pricelist_id": False,
                    "order_line": [
                        Command.create({"product_id": product.id, "product_uom_qty": quantity})
                        for product, quantity in lines
                    ],
                }
            )

        cls.confirmed = order(ana, (pump, 4))
        cls.confirmed.action_confirm()
        cls.quotation = order(dan, (pump, 2), (drill, 6))
        env.flush_all()

    def _shots(self):
        ref = self.env.ref
        channels = ref("deltatech_stock_channel.action_stock_channel").id
        orders = ref("sale.action_quotations_with_onboarding").id
        pickings = ref("stock.action_picking_tree_all").id
        teams = ref("sales_team.crm_team_action_config").id
        stock_menu, sale_menu = ref("stock.menu_stock_root").id, ref("sale.sale_menu_root").id

        def form(record, action, menu):
            return f"action={action}&menu_id={menu}&id={record.id}&model={record._name}&view_type=form"

        return [
            {
                "url": form(self.online, channels, stock_menu),
                "name": "01_canal_locatii.png",
                "wait": ".o_form_view .o_data_row",
                "highlight": ["div[name='block_sale']", "div[name='line_ids'] table"],
                "settle": 1500,
            },
            {
                "url": form(self.team, teams, sale_menu),
                "name": "02_echipa_canal.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='stock_channel_id']"],
                "settle": 1500,
            },
            {
                "url": form(self.quotation, orders, sale_menu),
                "name": "03_oferta_stoc_canal.png",
                "wait": ".o_form_view .o_data_row",
                "highlight": [
                    ".o_form_view .alert-warning",
                    "th[data-name='stock_channel_free_qty']",
                ],
                "settle": 1500,
            },
            {
                "url": form(self.quotation, orders, sale_menu),
                "name": "04_confirmare_refuzata.png",
                "wait": ".o_form_view .o_data_row",
                "eval": _js(
                    "const b = [...document.querySelectorAll(\"button[name='action_confirm']\")]"
                    ".find((e) => e.offsetParent); b.click(); await waitFor('.o_error_dialog, .modal'); await sleep(600);"
                ),
                "eval_wait": 1000,
                "highlight": [".modal .modal-body"],
                "settle": 1000,
            },
            {
                "url": form(self.confirmed.picking_ids, pickings, stock_menu),
                "name": "05_livrare_canal.png",
                "wait": ".o_form_view .o_data_row",
                "highlight": ["div[name='stock_channel_id']"],
                "settle": 1500,
            },
            {
                "url": f"action={ref('stock.action_stock_config_settings').id}&model=res.config.settings&view_type=form",
                "name": "06_setare_blocare.png",
                "wait": "#stock_reservation_lock",
                "timeout": 25000,
                "eval": _js(
                    "(await waitFor('#stock_reservation_lock')).scrollIntoView({block: 'center'}); await sleep(600);"
                ),
                "highlight": ["#stock_reservation_lock"],
                "settle": 1000,
            },
            {
                # The administrator does not have the "Reservation administrator" role.
                "url": form(self.confirmed.picking_ids, pickings, stock_menu),
                "name": "07_anulare_blocata.png",
                "wait": ".o_form_view .o_data_row",
                "eval": _js(
                    "(await waitFor('.o_cp_action_menus button')).click(); await sleep(600);"
                    "const labels = ['Anulați rezervarea', 'Unreserve'];"
                    "const item = [...document.querySelectorAll('.o-dropdown--menu .o-dropdown-item')]"
                    ".find((e) => labels.includes(e.textContent.trim())); item.click();"
                    "await waitFor('.modal .modal-body'); await sleep(600);"
                ),
                "eval_wait": 1000,
                "highlight": [".modal .modal-body"],
                "settle": 1000,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")
