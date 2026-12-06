# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Explicația cantității propuse la reaprovizionare" — generate în
# timpul testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seed: orizont de reaprovizionare 14 zile; „Vopsea lavabilă albă 15 L" cu furnizor (5 zile),
# multiplu „Bax 6", 8 buc. în stoc, o recepție de 6 și o livrare de 10 în orizont, plus o livrare
# de 15 după orizont, regulă Min 20 / Max 60; „Trafalet 25 cm" fără furnizor, regulă Min 5 / Max 10.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_replenishment_explain,l10n_ro,purchase_stock,\
#       deltatech_doc_screenshots --test-tags=/deltatech_replenishment_explain:TestReplenishmentExplainScreenshots \
#       --stop-after-init --http-port=8987 --gevent-port=8988
import json
import unittest
from datetime import timedelta

from odoo import Command, fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

ACTION_LABEL = {"ro_RO": "De ce această reaprovizionare?", "en_US": "Why this replenishment?"}

# Bifează rândul produsului în lista Reaprovizionare și deschide meniul Acțiuni.
SELECT_AND_OPEN_ACTIONS = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 40 && !document.querySelector('.o_data_row'); i++) {
        await sleep(250);
    }
    await sleep(600);
    for (const row of document.querySelectorAll('.o_data_row')) {
        if (row.textContent.includes(%(product)s)) {
            row.querySelector('td.o_list_record_selector').click();
            await sleep(500);
            break;
        }
    }
    for (let i = 0; i < 20 && !document.querySelector('.o_cp_action_menus [data-hotkey="u"]'); i++) {
        await sleep(250);
    }
    document.querySelector('.o_cp_action_menus [data-hotkey="u"]').click();
    await sleep(900);
"""

OPEN_MENU = "async () => {" + SELECT_AND_OPEN_ACTIONS + "}"

# Deschide explicația din meniul Acțiuni și derulează dialogul la secțiunea cerută (h5 nr. N).
OPEN_EXPLAIN = (
    "async () => {"
    + SELECT_AND_OPEN_ACTIONS
    + """
    for (const item of document.querySelectorAll('.o-dropdown--menu .o-dropdown-item')) {
        if (item.textContent.includes(%(label)s)) {
            item.click();
            break;
        }
    }
    for (let i = 0; i < 40 && !document.querySelector('.modal .o_replenishment_explain'); i++) {
        await sleep(250);
    }
    await sleep(900);
    const section = %(section)s;
    if (section) {
        const h5 = document.querySelectorAll('.modal .o_replenishment_explain h5')[section - 1];
        const body = document.querySelector('.modal .modal-body');
        body.scrollTop = h5.offsetTop - 12;
        await sleep(600);
    }
    %(after)s
}"""
)

# Apasă „Deschide raportul de prognoză” din subsolul dialogului.
CLICK_FORECAST = """
    document.querySelector(".modal button[name='action_open_forecast_report']").click();
    for (let i = 0; i < 60 && !document.querySelector('.o_forecasted_details_main_header'); i++) {
        await sleep(250);
    }
    await sleep(1500);
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestReplenishmentExplainScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_replenishment_explain"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "purchase.order" not in cls.env:
            raise unittest.SkipTest("purchase_stock neinstalat: scenariul are nevoie de ruta Cumpărare")
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        # deltatech_auto_reorder_rule (dacă e instalat) creează regula singur la produs nou
        env["ir.config_parameter"].sudo().set_bool("deltatech_auto_reorder_rule.dont_auto_create_rule", True)
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("stock.group_stock_manager", "uom.group_uom"):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
        # fără taxele implicite ale companiei de test (15%), care nu sunt cote RO
        company.write({"account_sale_tax_id": False, "account_purchase_tax_id": False, "horizon_days": 14})
        # ca un utilizator real: regulile manuale create de OdooBot fără nimic de comandat
        # sunt șterse de Odoo la deschiderea ecranului Reaprovizionare
        cls.admin_env = env(user=admin, context=dict(env.context, allowed_company_ids=[company.id]))
        aenv = cls.admin_env

        cls.warehouse = aenv["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse.name = "Depozit central"
        # Odoo 20: ruta Cumpărare ține de depozit („Buy to Resupply”), nu mai e selectabilă pe produs
        cls.warehouse.buy_to_resupply = True
        stock = cls.warehouse.lot_stock_id
        buy = env.ref("purchase_stock.route_warehouse0_buy")
        unit = env.ref("uom.product_uom_unit")
        cls.box = env["uom.uom"].create({"name": "Bax 6 buc", "relative_factor": 6, "relative_uom_id": unit.id})
        vendor = aenv["res.partner"].create({"name": "Furnizor Vopsele SRL"})

        cls.paint = aenv["product.product"].create(
            {
                "name": "Vopsea lavabilă albă 15 L",
                "default_code": "VL-15",
                "type": "consu",
                "is_storable": True,
                "standard_price": 180.0,
                "uom_ids": [Command.set(cls.box.ids)],
                "seller_ids": [Command.create({"partner_id": vendor.id, "price": 180.0, "delay": 5})],
            }
        )
        cls.roller = aenv["product.product"].create(
            {
                "name": "Trafalet 25 cm",
                "default_code": "TR-25",
                "type": "consu",
                "is_storable": True,
                "standard_price": 25.0,
            }
        )
        env["stock.quant"]._update_available_quantity(cls.paint, stock, 8)
        env["stock.quant"]._update_available_quantity(cls.roller, stock, 2)

        customer = aenv["res.partner"].create({"name": "Construct Expert SRL"})
        now = fields.Datetime.now()

        def picking(picking_type, partner, qty, days):
            pick = aenv["stock.picking"].create(
                {
                    "picking_type_id": picking_type.id,
                    "partner_id": partner.id,
                    "scheduled_date": now + timedelta(days=days),
                    "move_ids": [
                        Command.create(
                            {
                                "product_id": cls.paint.id,
                                "product_uom_qty": qty,
                                "uom_id": unit.id,
                                "location_id": picking_type.default_location_src_id.id
                                or env.ref("stock.stock_location_suppliers").id,
                                "location_dest_id": picking_type.default_location_dest_id.id
                                or env.ref("stock.stock_location_customers").id,
                            }
                        )
                    ],
                }
            )
            pick.action_confirm()
            pick.move_ids.date = now + timedelta(days=days)
            return pick

        picking(cls.warehouse.in_type_id, vendor, 6, 3)
        picking(cls.warehouse.out_type_id, customer, 10, 2)
        picking(cls.warehouse.out_type_id, customer, 15, 30)

        Orderpoint = aenv["stock.warehouse.orderpoint"]
        cls.op_paint = Orderpoint.create(
            {
                "product_id": cls.paint.id,
                "location_id": stock.id,
                "warehouse_id": cls.warehouse.id,
                "product_min_qty": 20,
                "product_max_qty": 60,
                "trigger": "manual",
                "replenishment_uom_id": cls.box.id,
            }
        )
        cls.op_roller = Orderpoint.create(
            {
                "product_id": cls.roller.id,
                "location_id": stock.id,
                "warehouse_id": cls.warehouse.id,
                "product_min_qty": 5,
                "product_max_qty": 10,
                "trigger": "manual",
                "route_id": buy.id,
            }
        )
        env.flush_all()

    # ------------------------------------------------------------------
    def _explain(self, product, section, name, highlight=None, settle=1500, after=""):
        return {
            "path": "/odoo/replenishment",
            "name": name,
            "wait": ".o_list_view",
            "timeout": 60000,
            "eval": {
                lang: OPEN_EXPLAIN
                % {"product": json.dumps(product.name), "label": json.dumps(label), "section": section, "after": after}
                for lang, label in ACTION_LABEL.items()
            },
            "eval_wait": 1500,
            "highlight": highlight or [],
            "settle": settle,
        }

    def _shots(self):
        return [
            {
                "path": "/odoo/replenishment",
                "name": "01_reaprovizionare_actiune.png",
                "wait": ".o_list_view",
                "timeout": 60000,
                "eval": OPEN_MENU % {"product": json.dumps(self.paint.name)},
                "highlight": {
                    lang: [f".o-dropdown--menu .o-dropdown-item:has-text('{label}')"]
                    for lang, label in ACTION_LABEL.items()
                },
            },
            self._explain(
                self.paint,
                0,
                "02_explicatie_sumar.png",
                highlight=[".modal .o_replenishment_explain > .alert", ".modal .o_replenishment_explain svg"],
            ),
            self._explain(self.paint, 1, "03_explicatie_prognoza_cantitate.png"),
            self._explain(self.paint, 3, "04_explicatie_orizont_riscuri.png"),
            self._explain(self.paint, 0, "05_raport_prognoza.png", settle=2500, after=CLICK_FORECAST),
            self._explain(self.roller, 4, "06_explicatie_fara_furnizor.png"),
            {
                "url": f"action={self.env.ref('stock.action_orderpoint').id}"
                f"&model=stock.warehouse.orderpoint&view_type=form&id={self.op_paint.id}",
                "name": "07_regula_buton_explicatie.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_explain_replenishment']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        menu = self.env.ref("stock.menu_reordering_rules_replenish").id
        action = self.env.ref("stock.action_replenishment").id
        row = f".o_data_row:has-text('{self.paint.name}')"
        return [
            {"goto": f"action={action}&menu_id={menu}", "wait": ".o_list_view", "timeout": 60000, "hold": 800},
            {
                "caption": "The rule proposes a quantity to order",
                "move": f"{row} td[name='qty_to_order']",
                "hold": 1800,
            },
            {"caption": "Select it and ask why", "click": f"{row} td.o_list_record_selector", "hold": 600},
            {"click": ".o_cp_action_menus [data-hotkey='u']", "wait_after": ".o-dropdown--menu", "hold": 600},
            {
                "click": ".o-dropdown--menu .o-dropdown-item:has-text('Why this replenishment?')",
                "wait_after": ".modal .o_replenishment_explain",
                "hold": 600,
            },
            {
                "caption": "Forecast versus Min and Max, at a glance",
                "move": ".modal .o_replenishment_explain svg",
                "hold": 2500,
            },
            {
                "caption": "Then the math, step by step",
                "eval": "() => { const b = document.querySelector('.modal .modal-body');"
                " const h = document.querySelectorAll('.modal .o_replenishment_explain h5')[1];"
                " b.scrollTo({top: h.offsetTop - 12, behavior: 'smooth'}); }",
                "hold": 2500,
            },
            {
                "caption": "And the risks the forecast cannot see",
                "eval": "() => { const b = document.querySelector('.modal .modal-body');"
                " const h = document.querySelectorAll('.modal .o_replenishment_explain h5')[3];"
                " b.scrollTo({top: h.offsetTop - 12, behavior: 'smooth'}); }",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
