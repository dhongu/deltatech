# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Accesul utilizatorilor pe depozit" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează doi gestionari cu rolul Inventar / Utilizator: Ana Ionescu, trecută în lista
# Utilizatori a depozitului „Depozit central", și Mihai Pop, care nu e în listă; plus două
# livrări pregătite din acel depozit. Mihai Pop primește eroarea la Validare, Ana Ionescu
# validează livrarea.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_warehouse_access,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_warehouse_access:TestWarehouseAccessScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

TAB_LABEL = {"ro_RO": "Utilizatori", "en_US": "Users"}

# Apasă Validează și așteaptă rezultatul (dialogul de eroare sau starea Efectuat). Ascunde întâi
# butonul „Alocă număr" adăugat de deltatech_picking_number, dacă e instalat în aceeași bază.
VALIDATE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const style = document.createElement('style');
    style.textContent = "button[name='action_get_number'] {display: none !important}";
    document.head.appendChild(style);
    document.querySelector("button[name='button_validate']").click();
    for (let i = 0; i < 40 && !document.querySelector('.modal .modal-body')
            && !document.querySelector(".o_statusbar_status button.o_arrow_button_current[data-value='done']"); i++) {
        await sleep(250);
    }
    await sleep(1200);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestWarehouseAccessScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_warehouse_access"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        # tabul Utilizatori din depozit e vizibil doar în modul dezvoltator (base.group_no_one, deci
        # URL cu debug=1) și doar cu mai multe depozite sau rute în mai mulți pași (notebook-ul
        # standard al formularului are grupurile stock.group_adv_location / group_stock_multi_warehouses)
        admin.group_ids = [
            Command.link(env.ref("stock.group_stock_manager").id),
            Command.link(env.ref("stock.group_stock_multi_warehouses").id),
        ]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        out_type = warehouse.out_type_id
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        out_type.with_context(lang="en_US").name = "Delivery Orders"
        out_type.with_context(lang="ro_RO").name = "Comenzi de livrare"
        cls.warehouse = warehouse
        env["stock.warehouse"].create({"name": "Depozit Brașov", "code": "BV", "company_id": company.id})
        stock = warehouse.lot_stock_id
        customers = env.ref("stock.stock_location_customers")

        stock_user = env.ref("stock.group_stock_user")
        restrict_group = env.ref(
            "deltatech_picking_restrict_entry_exit.group_picking_restrict_entry_exit", raise_if_not_found=False
        )
        groups = stock_user | (restrict_group or env["res.groups"])

        def user(name, login):
            return (
                env["res.users"]
                .with_context(no_reset_password=True)
                .create(
                    {
                        "name": name,
                        "login": login,
                        "password": login,
                        "company_id": company.id,
                        "company_ids": [Command.set(company.ids)],
                        "group_ids": [Command.set(groups.ids)],
                        "lang": "ro_RO",
                    }
                )
            )

        cls.allowed = user("Ana Ionescu", "ana.ionescu")
        cls.denied = user("Mihai Pop", "mihai.pop")
        warehouse.user_ids = [Command.set((admin | cls.allowed).ids)]

        def product(name, code, qty):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        paint = product("Vopsea lavabilă albă 15 L", "VL-15", 100)
        roller = product("Trafalet 25 cm", "TR-25", 100)
        # în 20 `is_company` e calculat (entitate comercială + CUI): nu se mai scrie direct
        customer = env["res.partner"].create({"name": "Magazin Casa Verde SRL", "city": "Cluj-Napoca", "lang": "ro_RO"})

        def delivery(origin):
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
                        for prod, qty in ((paint, 10), (roller, 8))
                    ],
                }
            )
            picking.action_confirm()
            picking.action_assign()
            return picking

        cls.picking_denied = delivery("S00042")
        cls.picking_allowed = delivery("S00043")
        env.flush_all()

    def _warehouse_path(self):
        action = self.env.ref("stock.action_warehouse_form")
        menu = self.env.ref("stock.menu_action_warehouse_form")
        return (
            f"/web?debug=1#action={action.id}&menu_id={menu.id}&model=stock.warehouse"
            f"&view_type=form&id={self.warehouse.id}"
        )

    def _picking_url(self, picking):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking&view_type=form&id={picking.id}"

    def _admin_shots(self):
        return [
            {
                "path": self._warehouse_path(),
                "name": "01_depozit_tab_utilizatori.png",
                "wait": ".o_form_view .o_notebook",
                "timeout": 60000,
                "click_tab": TAB_LABEL,
                "highlight": {
                    key: [f".o_notebook .nav-link:has-text('{label}')", "div[name='user_ids']"]
                    for key, label in TAB_LABEL.items()
                },
            },
        ]

    def _denied_shots(self):
        return [
            {
                "url": self._picking_url(self.picking_denied),
                "name": "02_validare_refuzata.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": VALIDATE,
                "highlight": [".modal-content"],
            },
        ]

    def _allowed_shots(self):
        return [
            {
                "url": self._picking_url(self.picking_allowed),
                "name": "03_validare_permisa.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": VALIDATE,
                "highlight": [".o_statusbar_status"],
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._admin_shots(), hide_systray=True, lang=lang)
        self.capture_screenshots(self._denied_shots(), login="mihai.pop", hide_systray=True, lang=lang)
        self.capture_screenshots(self._allowed_shots(), login="ana.ionescu", hide_systray=True, lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    def _gif_steps(self):
        tab = f".o_notebook .nav-link:has-text('{TAB_LABEL['en_US']}')"
        return [
            {"path": self._warehouse_path(), "wait": ".o_form_view .o_notebook", "timeout": 60000},
            {"caption": "Each warehouse can list the users allowed to validate", "click": tab, "hold": 600},
            {"caption": "Only these users can validate its transfers", "move": "div[name='user_ids']", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
