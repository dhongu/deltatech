# ©  2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses.html#odoo-apps).
#
# Capturi de ecran pentru fișa „Jurnalul de activitate pe transferuri" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează doi operatori de depozit care lucrează trei zile pe recepții, livrări și un
# transfer intern (confirmare, rezervare, modificări, mesaje, validare). Jurnalul se scrie
# doar pentru utilizatori reali, deci operațiile se fac cu `with_user`; înregistrările
# primelor două zile sunt mutate apoi pe datele lor, ca pivotul să aibă mai multe coloane.
#
# Rulare (stock_delivery doar pentru câmpul AWB, ca în livrările cu curier):
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_stock_picking_activity_report,stock_delivery,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_stock_picking_activity_report:TestPickingActivityScreenshots \
#       --stop-after-init --http-port=8987 --gevent-port=8988
import unittest
from datetime import timedelta

from markupsafe import Markup

from odoo import Command, fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


# Filtrul implicit „Luna aceasta" ar ascunde zilele seed-ului din luna trecută (la început de
# lună): îl scoatem, ca lista, pivotul și graficul să arate toate cele trei zile.
REMOVE_DEFAULT_FILTER = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const remove = document.querySelector('.o_searchview_facet .o_facet_remove');
    if (remove) {
        remove.click();
    }
    await sleep(1500);
}"""


# ca în chatter, la „Scrie notă": mesaj scris de operator (tip comment), notă internă
NOTE = {"message_type": "comment", "subtype_xmlid": "mail.mt_note"}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPickingActivityScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_stock_picking_activity_report"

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
        # tipurile de operație create în română nu au numele în engleză: le dăm pentru capturile EN
        for ptype, en, ro in (
            (warehouse.in_type_id, "Receipts", "Recepții"),
            (warehouse.out_type_id, "Delivery Orders", "Comenzi de livrare"),
            (warehouse.int_type_id, "Internal Transfers", "Transferuri interne"),
        ):
            ptype.with_context(lang="en_US").name = en
            ptype.with_context(lang="ro_RO").name = ro
        stock = warehouse.lot_stock_id
        shelf = env["stock.location"].create({"name": "Raft A1", "location_id": stock.id})
        cls.stock = stock
        customers = env.ref("stock.stock_location_customers")
        suppliers = env.ref("stock.stock_location_suppliers")

        def user(name, login):
            return (
                env["res.users"]
                .with_context(no_reset_password=True)
                .create(
                    {
                        "name": name,
                        "login": login,
                        "lang": "ro_RO",
                        "company_id": company.id,
                        "company_ids": [Command.set(company.ids)],
                        "group_ids": [
                            Command.set([env.ref("base.group_user").id, env.ref("stock.group_stock_user").id])
                        ],
                    }
                )
            )

        cls.ana = user("Ana Popescu", "ana.popescu")
        cls.mihai = user("Mihai Ionescu", "mihai.ionescu")

        def product(name, code, qty):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            if qty:
                env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        cls.npk = product("Îngrășământ NPK 15-15-15, sac 50 kg", "NPK-50", 120)
        cls.seed = product("Sămânță porumb hibrid, sac 25 kg", "SP-25", 80)
        cls.hose = product("Furtun irigații 1 țol, rolă 50 m", "FI-50", 15)

        def partner(name, city):
            return env["res.partner"].create({"name": name, "is_company": True, "city": city, "lang": "ro_RO"})

        cls.agro_supplier = partner("Agro Furnizor SRL", "Constanța")
        cls.farm = partner("Ferma Verde SRL", "Slobozia")
        cls.shop = partner("Magazin Agro Center SRL", "Buzău")

        def picking(ptype, part, origin, src, dest, lines):
            # fără mesajul „Transfer creat", scris în limba seed-ului și în capturile EN
            return (
                env["stock.picking"]
                .with_context(mail_create_nolog=True)
                .create(
                    {
                        "picking_type_id": ptype.id,
                        "partner_id": part.id if part else False,
                        "origin": origin,
                        "location_id": src.id,
                        "location_dest_id": dest.id,
                        "move_ids": [
                            Command.create(
                                {
                                    "product_id": p.id,
                                    "product_uom_qty": q,
                                    "location_id": src.id,
                                    "location_dest_id": dest.id,
                                }
                            )
                            for p, q in lines
                        ],
                    }
                )
            )

        def as_user(pick, usr):
            return pick.with_user(usr).with_context(lang="ro_RO")

        def validate(pick, usr):
            as_user(pick, usr).button_validate()

        Record = env["stock.picking.activity.record"]

        def shift(days):
            # înregistrările scrise „azi" de seed sunt mutate pe ziua lor din istoric
            Record.search([("change_date", "=", fields.Date.context_today(Record))]).write(
                {"change_date": fields.Date.context_today(Record) - timedelta(days=days)}
            )

        # Ziua 1 (acum două zile): recepția de la furnizor și o livrare
        receipt = picking(
            warehouse.in_type_id,
            cls.agro_supplier,
            "P00017",
            suppliers,
            stock,
            [(cls.npk, 200), (cls.seed, 100)],
        )
        as_user(receipt, cls.mihai).action_confirm()
        validate(receipt, cls.mihai)
        out1 = picking(warehouse.out_type_id, cls.farm, "S00051", stock, customers, [(cls.npk, 40), (cls.seed, 20)])
        as_user(out1, cls.ana).action_confirm()
        as_user(out1, cls.ana).action_assign()
        validate(out1, cls.ana)
        env.flush_all()
        shift(2)

        # Ziua 2 (ieri): un transfer intern și o livrare
        internal = picking(warehouse.int_type_id, None, False, stock, shelf, [(cls.hose, 10)])
        as_user(internal, cls.mihai).action_confirm()
        as_user(internal, cls.mihai).action_assign()
        validate(internal, cls.mihai)
        out2 = picking(warehouse.out_type_id, cls.shop, "S00052", stock, customers, [(cls.seed, 30)])
        as_user(out2, cls.ana).action_confirm()
        as_user(out2, cls.ana).action_assign()
        as_user(out2, cls.ana).message_post(
            body=Markup("<p>Clientul a confirmat telefonic livrarea de mâine.</p>"), **NOTE
        )
        validate(out2, cls.ana)
        env.flush_all()
        shift(1)

        # Ziua 3 (azi): livrarea cu cantitate modificată, AWB, mesaj și validare
        out3 = picking(warehouse.out_type_id, cls.farm, "S00053", stock, customers, [(cls.npk, 50), (cls.hose, 3)])
        as_user(out3, cls.ana).action_confirm()
        as_user(out3, cls.ana).action_assign()
        npk_move = out3.move_ids.filtered(lambda m: m.product_id == cls.npk)
        as_user(out3, cls.ana).write({"move_ids": [Command.update(npk_move.id, {"product_uom_qty": 45})]})
        # schimbarea necesarului anulează rezervarea liniei: se refă înainte de validare
        as_user(out3, cls.ana).action_assign()
        if "carrier_tracking_ref" in out3._fields:
            as_user(out3, cls.ana).write({"carrier_tracking_ref": "AWB 2026120300154"})
        as_user(out3, cls.ana).message_post(
            body=Markup("<p>Clientul a cerut 45 de saci în loc de 50; restul la comanda următoare.</p>"), **NOTE
        )
        validate(out3, cls.ana)
        # o livrare pregătită de alt operator, încă nevalidată
        out4 = picking(warehouse.out_type_id, cls.shop, "S00054", stock, customers, [(cls.hose, 2)])
        as_user(out4, cls.mihai).action_confirm()
        as_user(out4, cls.mihai).action_assign()
        as_user(out4, cls.mihai).message_post(body=Markup("<p>Marfa se ridică de client de la depozit.</p>"), **NOTE)
        env.flush_all()

        cls.out3 = out3
        cls.record = Record.search([("picking_id", "=", out3.id), ("user_id", "=", cls.ana.id)], limit=1)

    def _action(self, view_type, extra=""):
        action = self.env.ref("deltatech_stock_picking_activity_report.action_stock_picking_activity_record")
        menu = self.env.ref("deltatech_stock_picking_activity_report.menu_stock_picking_activity_record")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking.activity.record&view_type={view_type}{extra}"

    def _picking_url(self, picking):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        return f"action={action.id}&menu_id={menu.id}&model=stock.picking&view_type=form&id={picking.id}"

    def _recycle_url(self):
        rule = self.env.ref("deltatech_stock_picking_activity_report.data_recycle_model_stock_picking_activity")
        action = self.env.ref("data_recycle.action_data_recycle_config")
        menu = self.env.ref("data_recycle.menu_data_cleaning_root")
        return f"action={action.id}&menu_id={menu.id}&model=data_recycle.model&view_type=form&id={rule.id}"

    def _shots(self):
        return [
            {
                "url": self._picking_url(self.out3),
                "name": "01_livrare_activitate.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "hide_chatter": False,
                "settle": 2500,
                "highlight": [".o_statusbar_status", ".o-mail-Message:first-child"],
            },
            {
                "url": self._action("list"),
                "name": "02_lista_inregistrari.png",
                "wait": ".o_list_view .o_data_row",
                "eval": REMOVE_DEFAULT_FILTER,
                "highlight": ["th[data-name='change_date']", "th[data-name='user_id']"],
            },
            {
                "url": self._action("form", f"&id={self.record.id}"),
                "name": "03_inregistrare_jurnal.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": [
                    "div[name='has_validated']",
                    "div[name='exit_product_number']",
                    "div[name='activity_log']",
                ],
            },
            {
                "url": self._action("pivot"),
                "name": "04_pivot_operatori.png",
                "wait": ".o_pivot",
                "eval": REMOVE_DEFAULT_FILTER,
                "settle": 2000,
            },
            {
                "url": self._action("graph"),
                "name": "05_grafic_stari.png",
                "wait": ".o_graph_renderer",
                "eval": REMOVE_DEFAULT_FILTER,
                "settle": 2000,
            },
            {
                "url": self._recycle_url(),
                "name": "06_regula_curatare.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": ["div[name='recycle_mode']", "div[name='recycle_action']", "div[name='time_field_delta']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._picking_url(self.out3), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "Operators work on transfers as usual", "move": ".o_statusbar_status", "hold": 2200},
            {"goto": self._action("list"), "wait": ".o_list_view .o_data_row"},
            {"eval": REMOVE_DEFAULT_FILTER},
            {
                "caption": "Each picking gets one record per user and day",
                "move": "th[data-name='user_id']",
                "hold": 2200,
            },
            {"click": f".o_data_row:has(td:has-text('{self.out3.name}'))", "wait_after": "div[name='activity_log']"},
            {"caption": "Every change and message, with its time", "move": "div[name='activity_log']", "hold": 2800},
            {
                "caption": "Validations count the quantities handled",
                "move": "div[name='exit_product_number']",
                "hold": 2200,
            },
            {"goto": self._action("pivot"), "wait": ".o_pivot"},
            {"eval": REMOVE_DEFAULT_FILTER},
            {"caption": "The pivot compares operators day by day", "move": ".o_pivot table", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
