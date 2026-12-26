# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Numerotarea la cerere a transferurilor" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează secvența „Avize de însoțire" (prefix AVZ-) pusă ca secvență la cerere pe tipul
# de operație Livrări, două livrări deja numerotate și validate (a doua parțial, cu restanță
# fără număr), o livrare pregătită care primește numărul în capturi și o livrare numerotată
# apoi anulată (ștergerea e refuzată). Restanța primește în capturi numărul propriu AVZ-000005.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_picking_number,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_picking_number:TestPickingNumberScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Apasă butonul „Alocă număr" și așteaptă noua referință în titlul formularului.
ALLOCATE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("button[name='action_get_number']").click();
    for (let i = 0; i < 40 && !document.querySelector('.o_form_sheet h1')?.textContent.includes('AVZ-'); i++) {
        await sleep(250);
    }
    await sleep(800);
}"""

# Meniul Acțiune → Șterge → confirmare; așteaptă dialogul de eroare.
DELETE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_cp_action_menus button.dropdown-toggle, .o_cp_action_menus button').click();
    await sleep(800);
    const labels = ['Șterge', 'Delete'];
    const item = [...document.querySelectorAll('.o-dropdown--menu .o-dropdown-item, .o-dropdown--menu .dropdown-item')]
        .find((el) => labels.includes(el.textContent.trim()));
    item.click();
    for (let i = 0; i < 40 && !document.querySelector('.modal .modal-footer .btn-danger'); i++) {
        await sleep(250);
    }
    await sleep(400);
    document.querySelector('.modal .modal-footer .btn-danger').click();
    for (let i = 0; i < 40 && !document.querySelector('.o_error_dialog, .modal:has(.o_dialog_warning)'); i++) {
        await sleep(250);
    }
    await sleep(1000);
}"""

# Sortează lista după Referință (clic pe antetul coloanei), ca seria să apară în ordine.
SORT_BY_REFERENCE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("th[data-name='name']").click();
    await sleep(1200);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPickingNumberScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_picking_number"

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
        out_type = warehouse.out_type_id
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        out_type.with_context(lang="en_US").name = "Delivery Orders"
        out_type.with_context(lang="ro_RO").name = "Comenzi de livrare"
        cls.out_type = out_type
        stock = warehouse.lot_stock_id
        customers = env.ref("stock.stock_location_customers")

        cls.sequence = env["ir.sequence"].create(
            {
                "name": "Avize de însoțire a mărfii",
                # „Fără goluri": numărul următor stă în tabel, deci e tranzacțional (o secvență
                # „Standard" folosește o secvență PostgreSQL, care nu se anulează la rollback)
                "implementation": "no_gap",
                "prefix": "AVZ-",
                "padding": 6,
                "number_next": 1,
                "company_id": company.id,
            }
        )
        out_type.request_sequence_id = cls.sequence

        def product(name, code, qty):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        paint = product("Vopsea lavabilă albă 15 L", "VL-15", 100)
        roller = product("Trafalet 25 cm", "TR-25", 100)
        brush = product("Pensulă 50 mm", "PS-50", 100)

        def partner(name, city):
            # în 20 `is_company` e calculat (entitate comercială + CUI): nu se mai scrie direct
            return env["res.partner"].create({"name": name, "city": city, "lang": "ro_RO"})

        def delivery(customer, origin, lines):
            picking = env["stock.picking"].create(
                {
                    "picking_type_id": out_type.id,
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
            picking.action_confirm()
            picking.action_assign()
            return picking

        casa_verde = partner("Magazin Casa Verde SRL", "Cluj-Napoca")
        construct = partner("Construct Expert SRL", "Brașov")
        # două livrări deja numerotate și validate: AVZ-000001 integral, AVZ-000002 parțial
        # (8 din 12), cu restanța de 4 bucăți: pornește fără număr alocat, cu referința de lucru
        for customer, origin, lines, delivered in (
            (casa_verde, "S00040", [(paint, 4), (roller, 6)], None),
            (construct, "S00041", [(brush, 12)], 8),
        ):
            done = delivery(customer, origin, lines)
            done.action_get_number()
            if delivered:
                done.move_ids.quantity = delivered
            done.move_ids.picked = True
            res = done.button_validate()
            if isinstance(res, dict) and res.get("res_model"):
                env[res["res_model"]].with_context(**res["context"]).create({}).process()
            if delivered:
                cls.backorder = done.backorder_ids
        # o livrare care rămâne în ciornă (nu consumă număr)
        env["stock.picking"].create(
            {
                "picking_type_id": out_type.id,
                "partner_id": construct.id,
                "origin": "S00044",
                "location_id": stock.id,
                "location_dest_id": customers.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": roller.id,
                            "product_uom_qty": 3,
                            "location_id": stock.id,
                            "location_dest_id": customers.id,
                        }
                    )
                ],
            }
        )
        # livrarea pregătită care primește numărul în capturi (AVZ-000004)
        cls.ready = delivery(casa_verde, "S00042", [(paint, 10), (roller, 8)])
        # o livrare numerotată (AVZ-000003) apoi anulată: ștergerea ei este refuzată
        cls.cancelled = delivery(construct, "S00043", [(brush, 5)])
        cls.cancelled.action_get_number()
        cls.cancelled.action_cancel()
        env.flush_all()

    def _picking_url(self, picking):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking&view_type=form&id={picking.id}"

    def _list_url(self):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking&view_type=list"

    def _type_url(self):
        action = self.env.ref("stock.action_picking_type_list")
        menu = self.env.ref("stock.menu_pickingtype")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking.type&view_type=form&id={self.out_type.id}"

    def _shots(self):
        return [
            {
                "url": self._type_url(),
                "name": "01_tip_operatie_secventa_la_cerere.png",
                "wait": ".o_form_view div[name='request_sequence_id']",
                "timeout": 60000,
                "highlight": ["div[name='request_sequence_id']"],
            },
            {
                "url": self._picking_url(self.ready),
                "name": "02_livrare_inainte_de_numerotare.png",
                "wait": ".o_form_view",
                "highlight": [".o_form_sheet h1", "button[name='action_get_number']"],
            },
            {
                "url": self._picking_url(self.ready),
                "name": "03_livrare_cu_numar_alocat.png",
                "wait": ".o_form_view",
                "eval": ALLOCATE,
                "eval_wait": 1000,
                "highlight": [".o_form_sheet h1"],
            },
            {
                "url": self._list_url(),
                "name": "04_lista_livrari_numerotate.png",
                "wait": ".o_list_view .o_data_row",
                "eval": SORT_BY_REFERENCE,
            },
            {
                "url": self._picking_url(self.cancelled),
                "name": "05_stergere_refuzata.png",
                "wait": ".o_form_view",
                "eval": DELETE,
                "eval_wait": 1000,
                "highlight": {
                    "ro_RO": ".modal-content:has-text('a fost numerotat')",
                    "en_US": ".modal-content:has-text('has been numbered')",
                },
            },
            {
                "url": self._picking_url(self.backorder),
                "name": "06_restanta_fara_numar.png",
                "wait": ".o_form_view",
                "highlight": [
                    ".o_form_sheet h1",
                    "div[name='backorder_id']",
                    "button[name='action_get_number']",
                ],
            },
            {
                "url": self._picking_url(self.backorder),
                "name": "07_restanta_cu_numar_propriu.png",
                "wait": ".o_form_view",
                "eval": ALLOCATE,
                "eval_wait": 1000,
                "highlight": [".o_form_sheet h1", "div[name='backorder_id']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._picking_url(self.ready), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "A ready delivery still has its working reference", "move": ".o_form_sheet h1", "hold": 2200},
            {
                "caption": "Allocate the official number only when needed",
                "click": "button[name='action_get_number']",
                "wait_after": ".o_form_sheet h1:has-text('AVZ-')",
                "hold": 600,
            },
            {
                "caption": "The next number of the series becomes the reference",
                "move": ".o_form_sheet h1",
                "hold": 2500,
            },
            {"goto": self._list_url(), "wait": ".o_list_view .o_data_row", "eval": SORT_BY_REFERENCE},
            {
                "caption": "Numbered documents stay consecutive, without gaps",
                "move": ".o_list_table tbody",
                "hold": 2800,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
