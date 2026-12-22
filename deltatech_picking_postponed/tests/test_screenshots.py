# Copyright (C) 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Transferuri amânate" — generate în timpul testelor, pe compania
# „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN (static/description/en/) pentru
# readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seed: tipul de operație Livrări marcat Amânat, două livrări amânate și rezervate, una normală,
# parametrul backorders.postponed activ și o restanță creată cu Separă (deci amânată).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_picking_postponed,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_picking_postponed:TestPickingPostponedScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# câmpuri adăugate de alte module pe transfer (ex. deltatech_delivery_status), străine de fișă
HIDE_FIELDS = ["available_state", "delivery_state"]

# GIF: ascunde câmpurile altor module de pe transfer (hide_fields există doar la capturi).
HIDE_FOREIGN_FIELDS = """async () => {
    const style = document.createElement('style');
    const rule = (f) => `.o_wrap_input:has(div[name='${f}']),`
        + ` .o_wrap_label:has(+ .o_wrap_input div[name='${f}'])`;
    style.textContent = HIDE_FIELDS.map(rule).join(', ')
        + ' {display: none !important}';
    document.head.appendChild(style);
}""".replace("HIDE_FIELDS", str(HIDE_FIELDS))

# Aplică filtrul „Amânată" din căutarea transferurilor.
APPLY_POSTPONED_FILTER = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await sleep(800);
    const labels = ['Amânată', 'Postponed'];
    const item = [...document.querySelectorAll('.o_filter_menu .o-dropdown-item, .o_filter_menu .dropdown-item')]
        .find((el) => labels.includes(el.textContent.trim()));
    item.click();
    await sleep(1200);
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await sleep(600);
}"""

# Debifează „Amânată" și salvează transferul.
RELEASE_PICKING = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("div[name='postponed'] input").click();
    await sleep(500);
    document.querySelector('.o_form_button_save').click();
    for (let i = 0; i < 40 && document.querySelector('.ribbon'); i++) {
        await sleep(250);
    }
    await sleep(1200);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPickingPostponedScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_picking_postponed"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        out_type = warehouse.out_type_id
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        out_type.with_context(lang="en_US").name = "Delivery Orders"
        out_type.with_context(lang="ro_RO").name = "Comenzi de livrare"
        cls.out_type = out_type
        stock = warehouse.lot_stock_id
        customers = env.ref("stock.stock_location_customers")

        def product(name, code, qty):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        paint = product("Vopsea lavabilă albă 15 L", "VL-15", 40)
        roller = product("Trafalet 25 cm", "TR-25", 40)

        def partner(name, city):
            return env["res.partner"].create({"name": name, "is_company": True, "city": city, "lang": "ro_RO"})

        def delivery(customer, origin, lines, postponed):
            # fără mesajul „Transfer creat", scris în limba seed-ului și în capturile EN
            picking = (
                env["stock.picking"]
                .with_context(mail_create_nolog=True, mail_notrack=True)
                .create(
                    {
                        "picking_type_id": out_type.id,
                        "partner_id": customer.id,
                        "origin": origin,
                        "postponed": postponed,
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

        cls.postponed = delivery(
            partner("Magazin Casa Verde SRL", "Cluj-Napoca"), "S00051", [(paint, 10), (roller, 5)], True
        )
        delivery(partner("Construct Expert SRL", "Brașov"), "S00052", [(roller, 8)], True)
        delivery(partner("Amenajări Interioare SRL", "Iași"), "S00053", [(paint, 4)], False)

        # parametrul de sistem: restanțele și transferurile despărțite cu Separă se creează amânate
        cls.param = env["ir.config_parameter"].sudo().search([("key", "=", "backorders.postponed")])
        if cls.param:
            cls.param.value = "True"
        else:
            cls.param = env["ir.config_parameter"].sudo().create({"key": "backorders.postponed", "value": "True"})
        split = delivery(partner("Depozitul Nord SRL", "Bacău"), "S00054", [(roller, 10)], False)
        split.move_ids.quantity = 4
        split.with_context(mail_notrack=True).action_split_transfer()
        cls.backorder = env["stock.picking"].search([("backorder_id", "=", split.id)])

        # tipul de operație marcat la final, ca livrările de mai sus să nu-i preia bifa din context
        out_type.postponed = True
        env.flush_all()

    def _picking_url(self, picking=None):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        url = f"action={action.id}&menu_id={menu.id}&model=stock.picking"
        if picking:
            return f"{url}&view_type=form&id={picking.id}"
        return f"{url}&view_type=list"

    def _shots(self):
        type_action = self.env.ref("stock.action_picking_type_list")
        type_menu = self.env.ref("stock.menu_pickingtype")
        param_action = self.env.ref("base.ir_config_list_action")
        return [
            {
                "url": f"action={type_action.id}&menu_id={type_menu.id}&model=stock.picking.type"
                f"&view_type=form&id={self.out_type.id}",
                "name": "01_tip_operatie_amanat.png",
                "wait": ".o_form_view",
                "hide_fields": HIDE_FIELDS,
                "timeout": 60000,
                "highlight": "div[name='postponed']",
            },
            {
                "url": self._picking_url(self.postponed),
                "name": "02_transfer_amanat.png",
                "wait": ".o_form_view",
                "hide_fields": HIDE_FIELDS,
                "highlight": ["div[name='postponed']", ".o_statusbar_status"],
            },
            {
                "url": self._picking_url(self.postponed),
                "name": "03_validare_blocata.png",
                "wait": ".o_form_view",
                "hide_fields": HIDE_FIELDS,
                "click_btn": "button[name='button_validate']:visible",
                "wait_after": ".o_form_view",
                "settle": 4000,
                "highlight": ".modal-body",
            },
            {
                "url": self._picking_url(),
                "name": "04_lista_transferuri_amanate.png",
                "wait": ".o_list_view",
                "eval": APPLY_POSTPONED_FILTER,
                "highlight": {
                    "ro_RO": ".o_searchview_facet:has-text('Amânată')",
                    "en_US": ".o_searchview_facet:has-text('Postponed')",
                },
            },
            {
                "url": self._picking_url(self.postponed),
                "name": "05_transfer_eliberat.png",
                "wait": ".o_form_view",
                "hide_fields": HIDE_FIELDS,
                "eval": RELEASE_PICKING,
                "highlight": [
                    "div[name='postponed']",
                    ".o_statusbar_status",
                    "button[name='button_validate']:visible",
                ],
            },
            {
                "url": f"action={param_action.id}&model=ir.config_parameter&view_type=form&id={self.param.id}",
                "name": "06_parametru_restante_amanate.png",
                "wait": ".o_form_view",
                "hide_fields": HIDE_FIELDS,
            },
            {
                "url": self._picking_url(self.backorder),
                "name": "07_restanta_amanata.png",
                "wait": ".o_form_view",
                "hide_fields": HIDE_FIELDS,
                "highlight": ".o_wrap_label:has(+ .o_wrap_input div[name='backorder_id'])",
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._picking_url(self.postponed), "wait": ".o_form_view", "timeout": 60000},
            {"eval": HIDE_FOREIGN_FIELDS},
            {"caption": "This delivery is ready, but postponed", "move": ".ribbon", "hold": 2200},
            {"caption": "It waits instead of showing Ready", "move": ".o_statusbar_status", "hold": 2000},
            {
                "caption": "Validation is refused while it is postponed",
                "click": "button[name='button_validate']:visible",
                "wait_after": ".modal-body",
                "hold": 2500,
            },
            {"click": ".modal-footer button.btn-primary", "hold": 400},
            {"caption": "Releasing it takes one checkbox", "click": "div[name='postponed'] input", "hold": 800},
            {"click": ".o_form_button_save", "hold": 1500},
            {"caption": "Released: Ready to validate again", "move": ".o_statusbar_status", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
