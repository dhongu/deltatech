# Copyright (C) 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Responsabilul transferului după grupul categoriei" — generate în
# timpul testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seed: două echipe de depozit (grupuri de utilizatori), două categorii de produse legate de ele
# și patru livrări pregătite fără responsabil, una cu produse din ambele categorii.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_product_category_group,deltatech_doc_screenshots \
#       --test-tags=/deltatech_product_category_group:TestCategoryGroupScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Așteaptă un element din pagină (listele se randează asincron).
WAIT_FOR = """const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const waitFor = async (sel) => {
        for (let i = 0; i < 40 && !document.querySelector(sel); i++) {
            await sleep(250);
        }
        return document.querySelector(sel);
    };"""

# Afișează coloana opțională „Responsabil" (ascunsă implicit în lista de transferuri).
SHOW_RESPONSIBLE_COLUMN = """async () => {
    WAIT_FOR
    await waitFor('.o_list_table');
    if (!document.querySelector("th[data-name='user_id']")) {
        (await waitFor('.o_optional_columns_dropdown_toggle')).click();
        (await waitFor(".o_optional_columns_dropdown input[name='user_id']")).click();
        await waitFor("th[data-name='user_id']");
        document.querySelector('.o_optional_columns_dropdown_toggle').click();
        await sleep(400);
    }
}""".replace("WAIT_FOR", WAIT_FOR)

# Selectează toate transferurile din listă.
SELECT_ALL = """async () => {
    WAIT_FOR
    (await waitFor('thead .o_list_record_selector input')).click();
    await waitFor("button[name='responsible_determination']");
    await sleep(500);
}""".replace("WAIT_FOR", WAIT_FOR)

# Apasă butonul „Responsabil" și așteaptă completarea coloanei.
ASSIGN_RESPONSIBLE = """async () => {
    WAIT_FOR
    document.querySelector("button[name='responsible_determination']").click();
    await waitFor("td[name='user_id'] .o_m2o_avatar, td[name='user_id'] img");
    await sleep(1200);
}""".replace("WAIT_FOR", WAIT_FOR)


def chain(*scripts):
    """Rulează în ordine mai multe funcții JS asincrone, într-un singur ``eval``."""
    calls = " ".join(f"await ({script})();" for script in scripts)
    return f"async () => {{ {calls} }}"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestCategoryGroupScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_category_group"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                # butonul „Responsabil" e vizibil doar administratorilor de inventar
                "group_ids": [Command.link(env.ref("stock.group_stock_manager").id)],
            }
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        out_type = warehouse.out_type_id
        out_type.with_context(lang="en_US").name = "Delivery Orders"
        out_type.with_context(lang="ro_RO").name = "Comenzi de livrare"
        stock = warehouse.lot_stock_id
        customers = env.ref("stock.stock_location_customers")
        stock_user = env.ref("stock.group_stock_user")

        def team(name, name_en, people):
            group = env["res.groups"].create({"name": name_en})
            group.with_context(lang="ro_RO").name = name
            users = env["res.users"].create(
                [
                    {
                        "name": person,
                        "login": person.lower().replace(" ", "."),
                        "company_id": company.id,
                        "company_ids": [Command.set(company.ids)],
                        "group_ids": [Command.set([group.id, stock_user.id])],
                    }
                    for person in people
                ]
            )
            return group, users

        cls.paint_team, _paint_users = team("Echipa vopsele", "Paint team", ["Ana Pop", "Mihai Ionescu"])
        cls.tools_team, _tools_users = team("Echipa scule", "Tools team", ["Elena Dobre"])

        def category(name, name_en, group):
            categ = env["product.category"].create({"name": name_en, "user_group_id": group.id})
            categ.with_context(lang="ro_RO").name = name
            return categ

        cls.paint_categ = category("Vopsele", "Paints", cls.paint_team)
        tools_categ = category("Scule", "Tools", cls.tools_team)

        def product(name, code, categ):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "is_storable": True, "categ_id": categ.id}
            )
            env["stock.quant"]._update_available_quantity(prod, stock, 100)
            return prod

        paint = product("Vopsea lavabilă albă 15 L", "VL-15", cls.paint_categ)
        primer = product("Amorsă acrilică 5 L", "AM-5", cls.paint_categ)
        drill = product("Bormașină cu percuție 750 W", "BP-750", tools_categ)

        def delivery(customer, origin, lines):
            picking = (
                env["stock.picking"]
                .with_context(mail_create_nolog=True, mail_notrack=True)
                .create(
                    {
                        "picking_type_id": out_type.id,
                        "partner_id": env["res.partner"].create({"name": customer, "lang": "ro_RO"}).id,
                        "origin": origin,
                        "location_id": stock.id,
                        "location_dest_id": customers.id,
                        "move_ids": [
                            Command.create(
                                {
                                    "product_id": prod.id,
                                    "product_uom_qty": qty,
                                    "location_id": stock.id,
                                    "location_dest_id": customers.id,
                                }
                            )
                            for prod, qty in lines
                        ],
                    }
                )
            )
            picking.action_confirm()
            picking.action_assign()
            picking.user_id = False
            return picking

        delivery("Magazin Casa Verde SRL", "S00061", [(paint, 10)])
        delivery("Construct Expert SRL", "S00062", [(primer, 6)])
        delivery("Amenajări Interioare SRL", "S00063", [(drill, 2)])
        delivery("Depozitul Nord SRL", "S00064", [(paint, 4), (drill, 1)])
        env.flush_all()

    def _deliveries_url(self):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking&view_type=list"

    def _shots(self):
        group_action = self.env.ref("base.action_res_groups")
        categ_action = self.env.ref("product.product_category_action_form")
        return [
            {
                "url": f"action={group_action.id}&model=res.groups&view_type=form&id={self.paint_team.id}",
                "name": "01_grup_echipa.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": "div[name='user_ids']",
            },
            {
                "url": f"action={categ_action.id}&model=product.category&view_type=form&id={self.paint_categ.id}",
                "name": "02_categorie_grup_utilizatori.png",
                "wait": ".o_form_view",
                "highlight": "div[name='user_group_id']",
            },
            {
                "url": self._deliveries_url(),
                "name": "03_transferuri_selectate.png",
                "wait": ".o_list_view",
                "eval": chain(SHOW_RESPONSIBLE_COLUMN, SELECT_ALL),
                "highlight": "button[name='responsible_determination']",
            },
            {
                "url": self._deliveries_url(),
                "name": "04_responsabili_atribuiti.png",
                "wait": ".o_list_view",
                "eval": chain(SHOW_RESPONSIBLE_COLUMN, SELECT_ALL, ASSIGN_RESPONSIBLE),
                "eval_wait": 1500,
                "highlight": "td[name='user_id']",
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._deliveries_url(), "wait": ".o_list_view", "timeout": 60000},
            {"eval": SHOW_RESPONSIBLE_COLUMN},
            {"caption": "Ready deliveries, no responsible yet", "move": "th[data-name='user_id']", "hold": 2200},
            {"caption": "Select them all", "click": "thead .o_list_record_selector input", "hold": 1200},
            {
                "caption": "Responsible picks a user from the category team",
                "click": "button[name='responsible_determination']",
                "hold": 2500,
            },
            {"caption": "The work is spread evenly in each team", "move": "td[name='user_id']", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
