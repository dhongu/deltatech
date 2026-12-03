# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Transfer între depozite prin tranzit" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL": în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează două depozite (București, Cluj) legate printr-o locație de tranzit, tipurile de
# operație pentru cele două etape (livrare manuală, livrare automată, recepție) și câteva
# transferuri în stările din flux: unul pregătit (butonul Creare transfer), unul cu
# transferul secundar creat din asistent, unul validat în modul automat, o restanță și,
# cu opțiunea „Leagă al doilea transfer de primul", o recepție legată și gărzile ei.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_picking_transit,deltatech_doc_screenshots \
#       --test-tags=/deltatech_picking_transit:TestPickingTransitScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import Form, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Alege tipul de operație de recepție în asistentul „Creare transfer".
PICK_RECEPTION_TYPE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const input = document.querySelector(".modal div[name='operation_id'] input");
    input.focus();
    input.value = 'Cluj';
    input.dispatchEvent(new Event('input', {bubbles: true}));
    await sleep(1200);
    const item = document.querySelector('.o-autocomplete--dropdown-item a, .o-autocomplete--dropdown-item');
    if (item) {
        item.click();
        await sleep(800);
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPickingTransitScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_picking_transit"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        groups = [
            "stock.group_stock_manager",
            "stock.group_stock_multi_locations",
            "stock.group_stock_multi_warehouses",
        ]
        admin.group_ids = [Command.link(env.ref(xmlid).id) for xmlid in groups]

        cls.wh_buc = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.wh_buc.write({"name": "Depozit București", "code": "BUC"})
        cls.cluj_partner = env["res.partner"].create(
            {
                "name": "Depozit Cluj",
                "street": "Str. Fabricii nr. 5",
                "city": "Cluj-Napoca",
                "country_id": env.ref("base.ro").id,
                "parent_id": company.partner_id.id,
                "type": "delivery",
            }
        )
        cls.wh_cluj = env["stock.warehouse"].create(
            {"name": "Depozit Cluj", "code": "CLJ", "partner_id": cls.cluj_partner.id, "company_id": company.id}
        )
        cls.transit = env["stock.location"].create(
            {
                "name": "Tranzit București - Cluj",
                "usage": "transit",
                "location_id": cls.wh_buc.view_location_id.location_id.id,
                "company_id": company.id,
            }
        )
        stock_buc = cls.wh_buc.lot_stock_id
        stock_cluj = cls.wh_cluj.lot_stock_id

        picking_type = env["stock.picking.type"]
        cls.delivery_type = picking_type.create(
            {
                "name": "Livrare în tranzit",
                "code": "internal",
                "sequence_code": "TRO",
                "warehouse_id": cls.wh_buc.id,
                "company_id": company.id,
                "two_step_transfer_use": "delivery",
                "default_location_src_id": stock_buc.id,
                "default_location_dest_id": cls.transit.id,
            }
        )
        cls.auto_delivery_type = picking_type.create(
            {
                "name": "Livrare automată",
                "code": "internal",
                "sequence_code": "TRA",
                "warehouse_id": cls.wh_buc.id,
                "company_id": company.id,
                "two_step_transfer_use": "delivery",
                "auto_second_transfer": True,
                "default_location_src_id": stock_buc.id,
                "default_location_dest_id": cls.transit.id,
            }
        )
        cls.linked_delivery_type = picking_type.create(
            {
                "name": "Livrare legată",
                "code": "internal",
                "sequence_code": "TRL",
                "warehouse_id": cls.wh_buc.id,
                "company_id": company.id,
                "two_step_transfer_use": "delivery",
                "link_second_transfer": True,
                "default_location_src_id": stock_buc.id,
                "default_location_dest_id": cls.transit.id,
            }
        )
        cls.reception_type = picking_type.create(
            {
                "name": "Recepție din tranzit",
                "code": "internal",
                "sequence_code": "TRI",
                "warehouse_id": cls.wh_cluj.id,
                "company_id": company.id,
                "two_step_transfer_use": "reception",
                "default_location_src_id": cls.transit.id,
                "default_location_dest_id": stock_cluj.id,
            }
        )

        # secvențe no_gap: se anulează odată cu testul, deci numerele transferurilor
        # (BUC/TRO/00001...) sunt aceleași pe capturile RO și EN, la fiecare rulare
        picking_types = cls.delivery_type | cls.auto_delivery_type | cls.linked_delivery_type | cls.reception_type
        (picking_types | cls.wh_buc.int_type_id).sequence_id.write({"implementation": "no_gap"})

        def product(name, code, cost):
            return env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    "standard_price": cost,
                    "taxes_id": [Command.clear()],
                    "supplier_taxes_id": [Command.clear()],
                }
            )

        cls.cable = product("Cablu NYM 3x2,5 mm² (rolă 100 m)", "CBL-325", 410.0)
        cls.switch = product("Întrerupător simplu alb", "INT-01", 9.5)
        cls.socket = product("Priză dublă cu împământare", "PRZ-02", 14.0)
        for prod, qty in ((cls.cable, 40), (cls.switch, 600), (cls.socket, 400)):
            env["stock.quant"]._update_available_quantity(prod, stock_buc, qty)

        # 5. reatribuirea locației: un transfer intern din stocul cu rafturi (pasul 10)
        cls.shelf_a = env["stock.location"].create({"name": "Raft A", "location_id": stock_buc.id})
        cls.shelf_b = env["stock.location"].create({"name": "Raft B", "location_id": stock_buc.id})
        env["stock.quant"]._update_available_quantity(cls.switch, cls.shelf_b, 50)
        cls.picking_internal = env["stock.picking"].create(
            {
                "picking_type_id": cls.wh_buc.int_type_id.id,
                "location_id": stock_buc.id,
                "location_dest_id": stock_buc.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": cls.switch.id,
                            "product_uom_qty": 20,
                            "location_id": stock_buc.id,
                            "location_dest_id": stock_buc.id,
                        }
                    )
                ],
            }
        )
        cls.picking_internal.action_confirm()
        cls.picking_internal.action_assign()
        env.flush_all()

    def _seed_ready(self, lang):
        """Livrarea pregătită, cu butonul „Creare transfer" (pașii 3–6), creată în limba
        capturilor, ca mesajul de creare din chatter să fie în aceeași limbă."""
        env = self.env(context=dict(self.env.context, lang=lang))
        lines = [(self.cable, 5), (self.switch, 100), (self.socket, 60)]
        self.picking_ready = self._delivery(env, self.delivery_type, lines)
        env.flush_all()

    def _seed_flows(self, lang):
        """Fluxurile care scriu mesaje în chatter, în limba capturilor.

        Mesajele modulului se traduc la postare, în limba utilizatorului care face operația:
        create în setUpClass, ar apărea în engleză și pe capturile RO.
        """
        env = self.env(context=dict(self.env.context, lang=lang))
        # 2. recepția creată din asistent cât livrarea e Pregătit, apoi livrarea validată
        #    (pașii 5 și 6): ordinea recomandată, cu cantitățile cerute pe recepție
        wizard = (
            env["stock.picking.transfer.wizard"]
            .with_context(active_id=self.picking_ready.id)
            .create({"operation_id": self.reception_type.id})
        )
        wizard.confirm_transfer()
        self.reception = env["stock.picking"].search([("source_transfer_id", "=", self.picking_ready.id)])
        self._validate(self.picking_ready.with_env(env))
        self.reception.action_assign()
        # 3. modul automat: transferul secundar se creează la validare (pasul 8)
        self.picking_auto = self._delivery(
            env, self.auto_delivery_type, [(self.cable, 3), (self.socket, 40)], partner=self.cluj_partner
        )
        self._validate(self.picking_auto)
        self.reception_auto = env["stock.picking"].search([("source_transfer_id", "=", self.picking_auto.id)])
        # 4. livrare parțială: restanța nu creează un al doilea transfer de recepție (pasul 9)
        self.picking_partial = self._delivery(
            env, self.auto_delivery_type, [(self.switch, 200), (self.socket, 80)], partner=self.cluj_partner
        )
        self.picking_partial.move_ids.filtered(lambda m: m.product_id == self.socket).quantity = 50
        self.picking_partial.move_ids.picked = True
        res = self.picking_partial.button_validate()
        Form.from_action(env, res).save().process()
        self.backorder = self.picking_partial.backorder_ids

        env.flush_all()

    def _seed_linked(self, lang):
        """Livrarea cu tipul „Livrare legată" și recepția ei, creată din asistent cât livrarea e
        Pregătit (pașii 11–12). Pe recepție se completează de mână toate cantitățile, ca la
        validare să apară garda de ordine."""
        env = self.env(context=dict(self.env.context, lang=lang))
        self.picking_linked = self._delivery(env, self.linked_delivery_type, [(self.cable, 10), (self.switch, 100)])
        wizard = (
            env["stock.picking.transfer.wizard"]
            .with_context(active_id=self.picking_linked.id)
            .create({"operation_id": self.reception_type.id})
        )
        wizard.confirm_transfer()
        self.reception_linked = env["stock.picking"].search([("source_transfer_id", "=", self.picking_linked.id)])
        self._fill_quantities(self.reception_linked)
        env.flush_all()

    def _seed_linked_partial(self, lang):
        """Livrarea legată validată parțial, cu restanță: recepția rezervă doar ce a plecat
        (pasul 13)."""
        env = self.env(context=dict(self.env.context, lang=lang))
        self.reception_linked.move_ids.picked = False
        self.reception_linked.do_unreserve()
        picking = self.picking_linked.with_env(env)
        picking.move_ids.filtered(lambda m: m.product_id == self.cable).quantity = 6
        picking.move_ids.picked = True
        res = picking.button_validate()
        Form.from_action(env, res).save().process()
        env.flush_all()

    def _seed_linked_over(self, lang):
        """Pe recepție, cantitatea de cablu dusă peste ce a plecat (pasul 14)."""
        self.reception_linked.move_ids.filtered(lambda m: m.product_id == self.cable).quantity = 10
        self.reception_linked.move_ids.picked = True
        self.env.flush_all()

    @classmethod
    def _fill_quantities(cls, picking):
        """Cantitățile completate pe transfer, fără validare: validarea o face captura, din buton."""
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
        picking.move_ids.picked = True

    @classmethod
    def _delivery(cls, env, picking_type, lines, partner=None):
        src, dest = picking_type.default_location_src_id, picking_type.default_location_dest_id
        picking = env["stock.picking"].create(
            {
                "picking_type_id": picking_type.id,
                "partner_id": partner.id if partner else False,
                "location_id": src.id,
                "location_dest_id": dest.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": prod.id,
                            "product_uom_qty": qty,
                            "location_id": src.id,
                            "location_dest_id": dest.id,
                        }
                    )
                    for prod, qty in lines
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        return picking

    @classmethod
    def _validate(cls, picking):
        picking.move_ids.quantity = 0
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
        picking.move_ids.picked = True
        picking.button_validate()

    def _url(self, action_xmlid, menu_xmlid, model, res_id=None, view_type="form"):
        action = self.env.ref(action_xmlid)
        menu = self.env.ref(menu_xmlid)
        url = f"action={action.id}&menu_id={menu.id}&model={model}&view_type={view_type}"
        return f"{url}&id={res_id}" if res_id else url

    def _type_url(self, picking_type):
        return self._url(
            "stock.action_picking_type_list", "stock.menu_pickingtype", "stock.picking.type", picking_type.id
        )

    def _picking_url(self, picking):
        return self._url(
            "stock.action_picking_tree_internal", "stock.menu_stock_transfers", "stock.picking", picking.id
        )

    def _shots(self):
        """Capturile de dinainte de crearea recepției (pașii 1–4)."""
        return [
            {
                "url": self._type_url(self.delivery_type),
                "name": "01_tip_operatie_livrare_tranzit.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='two_step_transfer_use']",
                    "div[name='default_location_dest_id']",
                ],
            },
            {
                "url": self._type_url(self.reception_type),
                "name": "02_tip_operatie_receptie_tranzit.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='two_step_transfer_use']",
                    "div[name='default_location_src_id']",
                ],
            },
            {
                "url": self._picking_url(self.picking_ready),
                "name": "03_transfer_livrare_buton_creare.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='open_transfer_wizard']"],
            },
            {
                "url": self._picking_url(self.picking_ready),
                "name": "04_asistent_creare_transfer.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='open_transfer_wizard']",
                "wait_after": ".modal div[name='operation_id']",
                "eval": PICK_RECEPTION_TYPE,
                "eval_wait": 1200,
                "highlight": [".modal div[name='operation_id']", ".modal button[name='confirm_transfer']"],
            },
        ]

    def _shots_after(self):
        """Capturile de după crearea recepției (pașii 5–9), pe aceeași livrare."""
        transit_fields = ["div[name='two_step_transfer_use']", "div[name='auto_second_transfer']"]
        return [
            {
                "url": self._picking_url(self.reception),
                "name": "05_transfer_receptie_creat.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [
                    "div[name='partner_id']",
                    ".o-mail-Message:has-text('generat'), .o-mail-Message:has-text('generated')",
                ],
            },
            {
                "url": self._picking_url(self.picking_ready),
                "name": "06_transfer_livrare_dupa_creare.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [
                    "div[name='partner_id']",
                    ".o-mail-Message:has-text('generat'), .o-mail-Message:has-text('generated')",
                ],
            },
            {
                "url": self._type_url(self.auto_delivery_type),
                "name": "07_tip_operatie_automat.png",
                "wait": ".o_form_view",
                "highlight": transit_fields,
            },
            {
                "url": self._picking_url(self.picking_auto),
                "name": "08_transfer_automat_validat.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [
                    "div[name='partner_id']",
                    ".o-mail-Message:has-text('generat'), .o-mail-Message:has-text('generated')",
                ],
            },
            {
                "url": self._picking_url(self.backorder),
                "name": "09_restanta_mesaj_receptie.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [".o-mail-Message:has-text('restanțe'), .o-mail-Message:has-text('backorder will')"],
            },
        ]

    def _shots_sub_locations(self):
        return [
            {
                "url": self._picking_url(self.picking_internal),
                "name": "10_buton_reatribuire_locatie.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='reassign_location']"],
            },
        ]

    def _shots_linked(self):
        """Opțiunea „Leagă al doilea transfer de primul" (pașii 11–12)."""
        return [
            {
                "url": self._type_url(self.linked_delivery_type),
                "name": "11_tip_operatie_legat.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='two_step_transfer_use']", "div[name='link_second_transfer']"],
            },
            {
                "url": self._picking_url(self.reception_linked),
                "name": "12_receptie_legata_eroare_ordine.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_validate']",
                "wait_after": ".o_error_dialog",
                "highlight": [".o_error_dialog .modal-body"],
            },
        ]

    def _shots_linked_partial(self):
        return [
            {
                "url": self._picking_url(self.reception_linked),
                "name": "13_receptie_legata_rezervare_partiala.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='move_ids'] .o_data_row:first-child td[name='quantity']"],
            },
        ]

    def _shots_linked_over(self):
        return [
            {
                "url": self._picking_url(self.reception_linked),
                "name": "14_receptie_legata_eroare_cantitate.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_validate']",
                "wait_after": ".o_error_dialog",
                "highlight": [".o_error_dialog .modal-body"],
            },
        ]

    def _capture(self, lang):
        self._seed_ready(lang)
        self.capture_screenshots(self._shots(), hide_systray=True, lang=lang)
        self._seed_flows(lang)
        self.capture_screenshots(self._shots_after(), hide_systray=True, lang=lang)
        set_param = self.env["ir.config_parameter"].sudo().set_param
        set_param("deltatech_picking_transit.use_sub_locations", "True")
        try:
            self.capture_screenshots(self._shots_sub_locations(), hide_systray=True, lang=lang)
        finally:
            set_param("deltatech_picking_transit.use_sub_locations", False)
        self._seed_linked(lang)
        self.capture_screenshots(self._shots_linked(), hide_systray=True, lang=lang)
        self._seed_linked_partial(lang)
        self.capture_screenshots(self._shots_linked_partial(), hide_systray=True, lang=lang)
        self._seed_linked_over(lang)
        self.capture_screenshots(self._shots_linked_over(), hide_systray=True, lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")

    def _gif_steps(self):
        return [
            {"goto": self._picking_url(self.picking_ready), "wait": ".o_form_view"},
            {"caption": "Ship goods from one warehouse to another", "hold": 1500},
            {
                "move": "div[name='location_dest_id']",
                "caption": "First step: stock to the transit location",
                "hold": 1800,
            },
            {"caption": "Create the receiving transfer in one click"},
            {"click": "button[name='open_transfer_wizard']", "wait_after": ".modal div[name='operation_id']"},
            {"type": "Cluj", "into": ".modal div[name='operation_id'] input"},
            {"wait": ".o-autocomplete--dropdown-item", "hold": 800},
            {"click": ".o-autocomplete--dropdown-item:first-child", "hold": 800},
            {"caption": "Pick the reception operation type of the other warehouse", "hold": 1500},
            {"click": ".modal button[name='confirm_transfer']", "hold": 1200},
            {
                "caption": "Receiving transfer created: Contact is now the other warehouse",
                "move": "div[name='partner_id']",
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self._seed_ready("en_US")
        self.capture_gif(self._gif_steps(), lang="en_US")
