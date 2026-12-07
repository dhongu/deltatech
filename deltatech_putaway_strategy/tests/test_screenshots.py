# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Capacitatea rafturilor și strategia de așezare" —
# generate în timpul testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo (EN).
#
# Fluxul: capacitatea raftului, parametrul de căutare în sublocații, opțiunile tipurilor de
# operație, recepția în baxuri împărțită pe două rafturi, blocajul la validarea unei depășiri
# și livrarea care nu rezervă din rădăcina stocului.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_putaway_strategy,deltatech_doc_screenshots \
#       --test-tags=/deltatech_putaway_strategy:TestPutawayScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# bulina numerotată a evidențierii stă peste colțul celulei: celulele nu o mai taie
CELLS_VISIBLE_JS = (
    "() => document.querySelectorAll('.o_data_row td, .modal .o_list_renderer')"
    ".forEach((el) => (el.style.overflow = 'visible'))"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPutawayScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_putaway_strategy"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write(
            {
                "group_ids": [
                    Command.link(env.ref("stock.group_stock_multi_locations").id),
                    Command.link(env.ref("uom.group_uom").id),
                ]
            }
        )
        env["ir.config_parameter"].sudo().set_param("deltatech_putaway_strategy.search_sublocation", "True")
        cls.param = (
            env["ir.config_parameter"].sudo().search([("key", "=", "deltatech_putaway_strategy.search_sublocation")])
        )

        cls.warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
        cls.warehouse.name = "Depozit central"
        cls.stock = cls.warehouse.lot_stock_id
        Location = env["stock.location"]
        cls.raft_a1 = Location.create({"name": "Raft A1", "location_id": cls.stock.id, "max_products_leaf": 10})
        cls.raft_a2 = Location.create({"name": "Raft A2", "location_id": cls.stock.id, "max_products_leaf": 10})
        cls.raft_a3 = Location.create({"name": "Raft A3", "location_id": cls.stock.id, "max_products_leaf": 10})

        cls.pack = env.ref("uom.product_uom_pack_6")
        cls.oil = env["product.product"].create(
            {"name": "Ulei hidraulic HLP 46, bidon 20 L", "default_code": "ULEI-46", "is_storable": True}
        )
        cls.oil.product_tmpl_id.update_field_translations(
            "name", {"ro_RO": "Ulei hidraulic HLP 46, bidon 20 L", "en_US": "HLP 46 hydraulic oil, 20 L can"}
        )
        cls.filter = env["product.product"].create(
            {"name": "Filtru ulei hidraulic", "default_code": "FILT-01", "is_storable": True}
        )
        cls.filter.product_tmpl_id.update_field_translations(
            "name", {"ro_RO": "Filtru ulei hidraulic", "en_US": "Hydraulic oil filter"}
        )
        cls.supplier = env["res.partner"].create({"name": "Lubrifianți Demo SRL", "is_company": True})
        cls.customer = env["res.partner"].create({"name": "Utilaje Agricole Demo SRL", "is_company": True})

        env["stock.putaway.rule"].create(
            {"product_id": cls.oil.id, "location_in_id": cls.stock.id, "location_out_id": cls.raft_a1.id}
        )
        Quant = env["stock.quant"]
        # Raft A1 are deja 4 bidoane: mai are loc pentru 6, adică exact un bax
        Quant._update_available_quantity(cls.oil, cls.raft_a1, 4)
        # filtrele: 5 buc. recepționate, dar încă nepuse la raft (direct în stoc), și 8 buc. pe Raft A3
        Quant._update_available_quantity(cls.filter, cls.stock, 5)
        Quant._update_available_quantity(cls.filter, cls.raft_a3, 8)

        # opțiunile tipurilor de operație
        cls.int_type = cls.warehouse.int_type_id
        # fără Locații de stocare la crearea depozitului, transferurile interne sunt arhivate
        cls.int_type.write({"active": True, "avoid_putaway_rules": True})
        cls.out_type = cls.warehouse.out_type_id
        cls.out_type.write({"avoid_root_location_on_reservation": True, "reservation_method": "at_confirm"})

        # recepția de 2 baxuri (12 bidoane): regula trimite pe Raft A1, care nu are loc decât de un bax
        cls.receipt = cls._receipt("WH/IN/00101", 2, cls.pack)
        cls.receipt.action_confirm()
        # recepția pe care operatorul a dus-o forțat pe Raft A1: 8 bidoane peste cele 4 existente
        cls.receipt_over = cls._receipt("WH/IN/00102", 8)
        cls.receipt_over.action_confirm()
        cls.receipt_over.move_line_ids.write({"location_dest_id": cls.raft_a1.id})
        cls.receipt_over.move_ids.picked = True
        # recepția din GIF, încă în ciornă
        cls.receipt_gif = cls._receipt("WH/IN/00103", 2, cls.pack)

        # livrarea de filtre: rezervarea trebuie să ia de pe Raft A3, nu din rădăcina stocului
        cls.delivery = env["stock.picking"].create(
            {
                "picking_type_id": cls.out_type.id,
                "partner_id": cls.customer.id,
                "origin": "S00042",
                "location_id": cls.stock.id,
                "location_dest_id": env.ref("stock.stock_location_customers").id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": cls.filter.id,
                            "product_uom_qty": 6,
                            "location_id": cls.stock.id,
                            "location_dest_id": env.ref("stock.stock_location_customers").id,
                        }
                    )
                ],
            }
        )
        cls.delivery.name = "WH/OUT/00101"
        cls.delivery.action_confirm()

    @classmethod
    def _receipt(cls, name, qty, uom=None):
        env = cls.env
        supplier_loc = env.ref("stock.stock_location_suppliers")
        picking = env["stock.picking"].create(
            {
                "picking_type_id": cls.warehouse.in_type_id.id,
                "partner_id": cls.supplier.id,
                "origin": "P00042",
                "location_id": supplier_loc.id,
                "location_dest_id": cls.stock.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": cls.oil.id,
                            "product_uom_qty": qty,
                            "product_uom": (uom or cls.oil.uom_id).id,
                            "location_id": supplier_loc.id,
                            "location_dest_id": cls.stock.id,
                        }
                    )
                ],
            }
        )
        # numele fix: secvența recepțiilor nu revine la rollback, iar capturile trebuie să fie stabile
        picking.name = name
        return picking

    def _shots(self):
        receipt_form = f"id={self.receipt.id}&model=stock.picking&view_type=form"
        return [
            # 1. capacitatea raftului
            {
                "url": f"id={self.raft_a1.id}&model=stock.location&view_type=form",
                "name": "01_capacitate_raft.png",
                "wait": ".o_form_view",
                # pe tot grupul Capacitate: bulina pe câmp ar acoperi prima cifră a valorii
                "highlight": [".o_inner_group:has(div[name='max_products_leaf'])"],
            },
            # 2. parametrul de sistem pentru căutarea în sublocații
            {
                "url": f"id={self.param.id}&model=ir.config_parameter&view_type=form",
                "name": "02_parametru_cautare_sublocatii.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='key']", "div[name='value']"],
            },
            # 3. tipul de operație intern, care păstrează destinația aleasă
            {
                "url": f"id={self.int_type.id}&model=stock.picking.type&view_type=form",
                "name": "03_tip_operatie_fara_reguli_asezare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='avoid_putaway_rules']"],
            },
            # 4. tipul de operație de livrare, care nu rezervă din rădăcina stocului
            {
                "url": f"id={self.out_type.id}&model=stock.picking.type&view_type=form",
                "name": "04_tip_operatie_livrare_fara_radacina.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='avoid_root_location_on_reservation']"],
            },
            # 5. recepția confirmată, cu butonul Detalii
            {
                "url": receipt_form,
                "name": "05_receptie_baxuri_pregatita.png",
                "wait": ".o_form_view",
                "eval": CELLS_VISIBLE_JS,
                "highlight": [".o_data_row button[name='action_show_details']"],
            },
            # 6. operațiile detaliate: un bax pe Raft A1, restul pe Raft A2
            {
                "url": receipt_form,
                "name": "06_receptie_impartita_pe_rafturi.png",
                "wait": ".o_form_view",
                "click_btn": ".o_data_row button[name='action_show_details']",
                "wait_after": ".modal .o_list_view",
                "eval": CELLS_VISIBLE_JS,
                "highlight": [".modal .o_data_row td[name='location_dest_id']"],
            },
            # 7. blocajul la validarea unei recepții care ar depăși capacitatea raftului
            {
                "url": f"id={self.receipt_over.id}&model=stock.picking&view_type=form",
                "name": "07_eroare_depasire_capacitate.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_validate']:visible",
                "wait_after": ".modal .modal-body",
                "settle": 2500,
            },
            # 8. livrarea: rezervarea vine de pe raft, nu din rădăcina stocului
            {
                "url": f"id={self.delivery.id}&model=stock.picking&view_type=form",
                "name": "08_livrare_rezervata_de_pe_raft.png",
                "wait": ".o_form_view",
                "click_btn": ".o_data_row button[name='action_show_details']",
                "wait_after": ".modal .o_list_view",
                "eval": CELLS_VISIBLE_JS,
                # coloana Ridică de la este câmpul quant_id, nu location_id
                "highlight": [".modal .o_data_row td[name='quant_id']"],
            },
        ]

    def _check_seed(self):
        lines = self.receipt.move_line_ids
        self.assertEqual(
            sorted((ml.location_dest_id.name, ml.quantity) for ml in lines),
            [("Raft A1", 1.0), ("Raft A2", 1.0)],
            "recepția de 2 baxuri se împarte: un bax pe Raft A1, unul pe Raft A2",
        )
        self.assertEqual(self.delivery.move_line_ids.location_id, self.raft_a3)

    def _capture(self, lang="ro_RO"):
        # descrierea rândului urmează limba partenerului: aceeași cu interfața, ca sub produs
        # să nu apară încă o dată numele în cealaltă limbă
        (self.supplier | self.customer).lang = lang
        self.capture_screenshots(self._shots(), viewport=(1600, 900), hide_systray=True, lang=lang)

    def test_capture_fise(self):
        self._check_seed()
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        action = self.env.ref("stock.action_picking_tree_all")
        menu = self.env.ref("stock.menu_stock_root")
        receipt = f"action={action.id}&menu_id={menu.id}&id={self.receipt_gif.id}&model=stock.picking&view_type=form"
        return [
            {"goto": receipt, "wait": ".o_form_view"},
            {"caption": "Two packs of six cans arrive for shelf A1", "hold": 2200},
            {"caption": "Shelf A1 has room for only one more pack", "hold": 2200},
            {"caption": "Confirming the receipt applies the putaway", "click": "button[name='action_confirm']"},
            {"wait": "button[name='button_validate']", "hold": 1200},
            {
                "caption": "The line is split by the free room on each shelf",
                "click": ".o_data_row button[name='action_show_details']",
                "wait_after": ".modal .o_list_view",
            },
            {
                "caption": "One pack on shelf A1, the other on shelf A2",
                "move": ".modal .o_data_row:first-child td[name='location_dest_id']",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # recepțiile din seed ocupă deja raftul: le anulăm, ca GIF-ul să plece de la același stoc
        (self.receipt | self.receipt_over).action_cancel()
        self.supplier.lang = "en_US"
        self.capture_gif(self._gif_steps(), lang="en_US")
