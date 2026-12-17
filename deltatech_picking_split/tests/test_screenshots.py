# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Împărțirea manuală a transferului" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează patru produse stocabile cu stoc diferit și două livrări confirmate și rezervate:
# una cu stoc doar pentru o parte din linii (se împarte în pașii 1–4) și una cu stoc
# pentru tot (fereastra refuză împărțirea, pasul 5).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_picking_split,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_picking_split:TestPickingSplitScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

ACTION_LABEL = {"ro_RO": "Restanță manuală", "en_US": "Manual Backorder"}

# Deschide meniul Acțiune (butonul ⋮) al formularului.
OPEN_ACTION_MENU = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_cp_action_menus button.dropdown-toggle, .o_cp_action_menus button').click();
    await sleep(800);
}"""

# Deschide fereastra „Restanță manuală" din meniul Acțiune.
OPEN_WIZARD = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_cp_action_menus button.dropdown-toggle, .o_cp_action_menus button').click();
    await sleep(800);
    const labels = ['Restanță manuală', 'Manual Backorder'];
    const item = [...document.querySelectorAll('.o-dropdown--menu .o-dropdown-item, .o-dropdown--menu .dropdown-item')]
        .find((el) => labels.includes(el.textContent.trim()));
    item.click();
    for (let i = 0; i < 40 && !document.querySelector('.modal .o_list_renderer'); i++) {
        await sleep(250);
    }
    await sleep(600);
}"""

# Deschide fereastra și apasă Aplică.
APPLY_WIZARD = (
    OPEN_WIZARD[: OPEN_WIZARD.rindex("}")]
    + """
    document.querySelector(".modal button[name='do_create_backorder']").click();
    for (let i = 0; i < 40 && document.querySelector('.modal .o_list_renderer'); i++) {
        await sleep(250);
    }
    await sleep(1500);
}"""
)

# Deschide restanța nouă din linkul mesajului postat în chatter-ul transferului original.
OPEN_BACKORDER_FROM_CHATTER = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const selector = ".o-mail-Message a[data-oe-model='stock.picking']";
    for (let i = 0; i < 40 && !document.querySelector(selector); i++) {
        await sleep(250);
    }
    document.querySelector(selector).click();
    for (let i = 0; i < 40 && !document.querySelector("div[name='backorder_id'] a"); i++) {
        await sleep(250);
    }
    await sleep(1200);
}"""

# GIF: chatter-ul e ascuns, deci restanța se deschide după id, căutată prin RPC.
OPEN_BACKORDER_BY_RPC = """async () => {
    const id = parseInt(location.pathname.split('/').pop());
    const res = await fetch('/web/dataset/call_kw/stock.picking/search_read', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({jsonrpc: '2.0', method: 'call', params: {
            model: 'stock.picking', method: 'search_read',
            args: [[['backorder_id', '=', id]], ['id']], kwargs: {},
        }}),
    });
    const data = await res.json();
    location.href = location.pathname.replace(/\\/\\d+$/, '/' + data.result[0].id);
}"""

# După reîncărcare, bara de iconuri și chatter-ul revin: le ascundem din nou, ca la începutul GIF-ului.
HIDE_NOISE_AFTER_RELOAD = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 60 && !document.querySelector("div[name='backorder_id']"); i++) {
        await sleep(250);
    }
    const style = document.createElement('style');
    style.textContent = '.o_menu_systray, .o-tooltip, .o-mail-Form-chatter, .o-mail-ChatterContainer'
        + ' {display: none !important}';
    document.head.appendChild(style);
    await sleep(400);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPickingSplitScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_picking_split"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [Command.link(env.ref("stock.group_stock_manager").id)]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        warehouse.out_type_id.with_context(lang="en_US").name = "Delivery Orders"
        warehouse.out_type_id.with_context(lang="ro_RO").name = "Comenzi de livrare"
        stock = warehouse.lot_stock_id
        customers = env.ref("stock.stock_location_customers")

        def product(name, code, qty):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            if qty:
                env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        cls.paint = product("Vopsea lavabilă albă 15 L", "VL-15", 6)
        cls.roller = product("Trafalet 25 cm", "TR-25", 20)
        cls.tape = product("Bandă de mascare 48 mm", "BM-48", 0)
        cls.brush = product("Pensulă 50 mm", "PS-50", 30)

        def partner(name, city):
            return env["res.partner"].create({"name": name, "is_company": True, "city": city, "lang": "ro_RO"})

        def delivery(customer, origin, lines):
            # fără mesajul „Transfer creat", scris în limba seed-ului și în capturile EN
            picking = (
                env["stock.picking"]
                .with_context(mail_create_nolog=True)
                .create(
                    {
                        "picking_type_id": warehouse.out_type_id.id,
                        "partner_id": customer.id,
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
            return picking

        # stoc pentru o parte: vopsea 6 din 10, trafalet complet, bandă deloc
        cls.partial = delivery(
            partner("Magazin Casa Verde SRL", "Cluj-Napoca"),
            "S00042",
            [(cls.paint, 10), (cls.roller, 8), (cls.tape, 12)],
        )
        # stoc pentru tot: fiecare linie își păstrează tot necesarul
        cls.full = delivery(
            partner("Construct Expert SRL", "Brașov"),
            "S00043",
            [(cls.roller, 5), (cls.brush, 10)],
        )
        env.flush_all()

    def _picking_url(self, picking):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking&view_type=form&id={picking.id}"

    def _shots(self):
        return [
            {
                "url": self._picking_url(self.partial),
                "name": "01_livrare_meniu_actiune.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": OPEN_ACTION_MENU,
                "highlight": {
                    key: f".o-dropdown--menu .o-dropdown-item:has-text('{label}')"
                    for key, label in ACTION_LABEL.items()
                },
            },
            {
                "url": self._picking_url(self.partial),
                "name": "02_fereastra_restanta_manuala.png",
                "wait": ".o_form_view",
                "eval": OPEN_WIZARD,
                "highlight": [".modal th[data-name='kept_qty']", ".modal button[name='do_create_backorder']"],
            },
            {
                "url": self._picking_url(self.partial),
                "name": "03_livrare_dupa_impartire.png",
                "wait": ".o_form_view",
                "eval": APPLY_WIZARD,
                "eval_wait": 1500,
                "hide_chatter": False,
                "highlight": [
                    "div[name='move_ids'] th[data-name='product_uom_qty']",
                    ".o-mail-Message a[data-oe-model='stock.picking']",
                ],
            },
            {
                "url": self._picking_url(self.partial),
                "name": "04_restanta_noua.png",
                "wait": ".o_form_view",
                "eval": OPEN_BACKORDER_FROM_CHATTER,
                "eval_wait": 1500,
                "highlight": ["div[name='backorder_id']", "div[name='move_ids'] th[data-name='product_uom_qty']"],
            },
            {
                "url": self._picking_url(self.full),
                "name": "05_impartire_refuzata.png",
                "wait": ".o_form_view",
                "eval": APPLY_WIZARD,
                "eval_wait": 1500,
                "highlight": {
                    "ro_RO": ".modal-body:has-text('Nimic de mutat')",
                    "en_US": ".modal-body:has-text('Nothing to move')",
                },
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        item = f".o-dropdown--menu .o-dropdown-item:has-text('{ACTION_LABEL['en_US']}')"
        return [
            {"goto": self._picking_url(self.partial), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "Only part of this delivery is in stock", "move": "div[name='move_ids']", "hold": 2200},
            {"caption": "The split starts from the Action menu", "click": ".o_cp_action_menus button"},
            {"click": item, "wait_after": ".modal .o_list_renderer", "hold": 600},
            {
                "caption": "Each line proposes what can ship today",
                "move": ".modal th[data-name='kept_qty']",
                "hold": 2500,
            },
            {"click": ".modal button[name='do_create_backorder']", "wait_after": ".o_form_view:not(:has(.modal))"},
            {
                "caption": "The kept quantities stay here, still reserved",
                "move": "div[name='move_ids']",
                "hold": 2200,
            },
            {"caption": "The rest moves to a new backorder", "hold": 1200},
            {"eval": OPEN_BACKORDER_BY_RPC},
            {"eval": HIDE_NOISE_AFTER_RELOAD},
            {"caption": "Linked to the original, to prepare later", "move": "div[name='backorder_id']", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
