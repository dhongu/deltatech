# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „EUDR pentru lemn" — generate în timpul testelor, pe compania
# „Demo Mobila SRL" în RON: în RO pentru fișă și în EN (static/description/en/) pentru
# readme/USAGE.md, plus GIF-ul demo EN.
#
# Seed: cherestea de stejar (4407) și masă de stejar (940360), urmărite pe loturi; două recepții
# de la un furnizor operator din RO, cu DDS; o recepție fără date EUDR (validată cu „Doar
# avertisment"); un loc de producție din Ucraina și recepția ca operator, care creează declarația
# de depus; producția mesei din cele două loturi de cherestea; vânzarea, livrarea și factura mesei.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_eudr,deltatech_doc_screenshots \
#       --test-tags=/deltatech_eudr:TestEudrScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import json
import unittest

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

SCROLL_TO_EUDR_SETTINGS = """() => {
    const box = document.querySelector('#eudr_role');
    if (box) { box.closest('.app_settings_block, .o_settings_container, .o_setting_container')?.previousElementSibling?.scrollIntoView({block: 'start'}) || box.scrollIntoView({block: 'start'}); }
}"""

POLYGON = {
    "type": "Feature",
    "properties": {"ProducerName": "Ukrlis LLC", "Area": 12.4},
    "geometry": {
        "type": "Polygon",
        "coordinates": [
            [
                [24.712301, 48.301245],
                [24.719876, 48.301245],
                [24.719876, 48.306612],
                [24.712301, 48.306612],
                [24.712301, 48.301245],
            ]
        ],
    },
}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestEudrScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_eudr"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Mobila SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager", "stock.group_production_lot"):
            group = env.ref(xmlid)
            admin.group_ids = [Command.link(group.id)]
            env.user.group_ids = [Command.link(group.id)]
        company.sudo().write(
            {
                "eudr_role": "downstream",
                "eudr_eori": "RO12345678",
                "eudr_missing_policy": "block",
                "eudr_traces_environment": "acceptance",
                "eudr_traces_username": "demo.mobila",
                "eudr_traces_auth_key": "x" * 40,
                "eudr_traces_client_id": "eudr-test",
                "eudr_traces_key_expiry": fields.Date.from_string("2028-11-30"),
            }
        )
        cls.company = company
        cls.warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse.write({"name": "Depozit central", "code": "DEP"})
        for lang, rec, out in (("en_US", "Receipts", "Delivery Orders"), ("ro_RO", "Recepții", "Livrări")):
            cls.warehouse.in_type_id.with_context(lang=lang).name = rec
            cls.warehouse.out_type_id.with_context(lang=lang).name = out
        cls.stock = cls.warehouse.lot_stock_id
        cls.production_loc = env["stock.location"].search(
            [("usage", "=", "production"), ("company_id", "in", (company.id, False))], limit=1
        )
        ro, ua = env.ref("base.ro"), env.ref("base.ua")

        product = env["product.product"]
        cls.lumber = product.create(
            {
                "name": "Cherestea stejar 50 mm",
                "is_storable": True,
                "tracking": "lot",
                "weight": 245.0,
                "volume": 0.35,
                "company_id": company.id,
                "eudr_relevant": True,
                "eudr_hs_code_id": env.ref("deltatech_eudr.hs_4407").id,
                "eudr_species_common": "Stejar",
                "eudr_species_scientific": "Quercus robur",
            }
        )
        cls.table = product.create(
            {
                "name": "Masă stejar masiv 180x90",
                "is_storable": True,
                "tracking": "lot",
                "list_price": 3200.0,
                "volume": 0.12,
                "company_id": company.id,
                "eudr_relevant": True,
                "eudr_hs_code_id": env.ref("deltatech_eudr.hs_940360").id,
                "eudr_species_common": "Stejar",
                "eudr_species_scientific": "Quercus robur",
            }
        )
        partner = env["res.partner"]
        cls.sawmill = partner.create({"name": "Gater Carpați SRL", "city": "Vatra Dornei", "country_id": ro.id})
        cls.ua_supplier = partner.create({"name": "Ukrlis LLC", "city": "Ivano-Frankivsk", "country_id": ua.id})
        cls.client = partner.create(
            {
                "name": "Casa Lemnului SRL",
                "street": "Str. Morii 12",
                "city": "Brașov",
                "country_id": ro.id,
                "email": "comenzi@casalemnului.example",
                "lang": "ro_RO",
                "website": "https://casalemnului.example",
            }
        )

        statement = env["eudr.statement"]
        cls.dds_a = statement.create(
            {
                "reference": "26ROK7Q2M4XP8D",
                "verification": "VN7Q2M4X",
                "partner_id": cls.sawmill.id,
                "activity": "domestic",
                "hs_code_id": env.ref("deltatech_eudr.hs_4407").id,
                "species_common": "Stejar",
                "species_scientific": "Quercus robur",
                "net_mass_kg": 980.0,
                "supplementary_unit": "MTQ",
                "supplementary_qty": 1.4,
            }
        )
        cls.dds_b = statement.create(
            {"reference": "26RO3HT9WB2LKC", "verification": "VNHT9WB2", "partner_id": cls.sawmill.id}
        )
        cls.receipt_a = cls._receipt(cls.sawmill, "L-2026-118", 4.0, statements=cls.dds_a)
        cls.receipt_b = cls._receipt(cls.sawmill, "L-2026-121", 3.0, statements=cls.dds_b)

        company.eudr_missing_policy = "warn"
        cls.receipt_missing = cls._receipt(cls.sawmill, "L-2026-130", 2.0)
        company.eudr_missing_policy = "block"

        cls.place = env["eudr.production.place"].create(
            {
                "name": "Parcela 45A Nadvirna",
                "reference": "Cadastru 2624455100:01:003:0045",
                "producer_id": cls.ua_supplier.id,
                "country_id": ua.id,
                "area_ha": 12.4,
                "harvest_date_from": fields.Date.from_string("2026-09-01"),
                "harvest_date_to": fields.Date.from_string("2026-10-15"),
                "geojson": json.dumps(POLYGON),
                "company_id": company.id,
            }
        )
        cls.receipt_import = cls._receipt(cls.ua_supplier, "L-UA-0042", 5.0, places=cls.place)
        cls.draft_statement = cls.receipt_import.eudr_statement_ids.filtered(lambda s: s.state == "draft")

        lots = (cls.receipt_a | cls.receipt_b).move_line_ids.lot_id
        consumed = env["stock.move.line"]
        for lot in lots:
            consumed |= cls._move_done(cls.lumber, lot, cls.stock, cls.production_loc, 1.0)
        cls.table_lot = env["stock.lot"].create(
            {"name": "M-2026-0007", "product_id": cls.table.id, "company_id": company.id}
        )
        produced = cls._move_done(cls.table, cls.table_lot, cls.production_loc, cls.stock, 1.0)
        produced.consume_line_ids = [Command.set(consumed.ids)]

        order = env["sale.order"].create(
            {
                "partner_id": cls.client.id,
                "warehouse_id": cls.warehouse.id,
                "order_line": [Command.create({"product_id": cls.table.id, "product_uom_qty": 1.0})],
            }
        )
        order.action_confirm()
        cls.delivery = order.picking_ids
        cls.delivery.move_ids.move_line_ids.write({"lot_id": cls.table_lot.id, "quantity": 1.0})
        cls.delivery.move_ids.picked = True
        cls.delivery.button_validate()
        cls.invoice = order._create_invoices()
        cls.invoice.invoice_date = fields.Date.context_today(cls.invoice)
        cls.invoice.action_post()

        cls.dds_a.write(
            {"verify_result": "EXISTING_USABLE", "verify_status": "AVAILABLE", "verify_date": fields.Datetime.now()}
        )

        # recepția rămasă în lucru, pentru GIF
        cls.receipt_gif = cls._receipt(cls.sawmill, "L-2026-140", 6.0, validate=False)
        env.flush_all()

    @classmethod
    def _receipt(cls, partner, lot_name, qty, statements=None, places=None, validate=True):
        picking = cls.env["stock.picking"].create(
            {
                "partner_id": partner.id,
                "picking_type_id": cls.warehouse.in_type_id.id,
                "location_id": cls.env.ref("stock.stock_location_suppliers").id,
                "location_dest_id": cls.stock.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": cls.lumber.id,
                            "product_uom_qty": qty,
                            "location_id": cls.env.ref("stock.stock_location_suppliers").id,
                            "location_dest_id": cls.stock.id,
                        }
                    )
                ],
            }
        )
        if statements:
            picking.eudr_statement_ids = [Command.set(statements.ids)]
        if places:
            picking.eudr_production_place_ids = [Command.set(places.ids)]
        picking.action_confirm()
        picking.move_ids.move_line_ids.write({"lot_name": lot_name, "quantity": qty})
        picking.move_ids.picked = True
        if validate:
            picking.button_validate()
        return picking

    @classmethod
    def _move_done(cls, product, lot, src, dest, qty):
        move = cls.env["stock.move"].create(
            {"product_id": product.id, "product_uom_qty": qty, "location_id": src.id, "location_dest_id": dest.id}
        )
        move._action_confirm()
        move._action_assign()
        if not move.move_line_ids:
            cls.env["stock.move.line"].create(
                {"move_id": move.id, "product_id": product.id, "location_id": src.id, "location_dest_id": dest.id}
            )
        move.move_line_ids.write({"lot_id": lot.id, "quantity": qty})
        move.picked = True
        move._action_done()
        return move.move_line_ids

    def _form(self, model, rec_id):
        return f"id={rec_id}&model={model}&view_type=form"

    def _action(self, xmlid, menu=None):
        url = f"action={self.env.ref(xmlid).id}"
        if menu:
            url += f"&menu_id={self.env.ref(menu).id}"
        return url

    def _shots(self):
        eudr_tab = {"ro_RO": "EUDR", "en_US": "EUDR"}
        return [
            {
                "url": self._action("stock.action_stock_config_settings", "stock.menu_stock_general_settings"),
                "name": "01_setari_eudr.png",
                "wait": "#eudr_role",
                "timeout": 60000,
                "eval": SCROLL_TO_EUDR_SETTINGS,
                "highlight": ["div[name='eudr_missing_policy']", "#eudr_traces"],
                "settle": 2000,
            },
            {
                "url": self._action("deltatech_eudr.eudr_hs_code_action", "deltatech_eudr.menu_eudr_hs_code"),
                "name": "02_pozitii_hs_anexa_i.png",
                "wait": ".o_list_view",
            },
            {
                "url": self._form("product.template", self.lumber.product_tmpl_id.id),
                "name": "03_produs_tab_eudr.png",
                "wait": ".o_form_view",
                "click_tab": eudr_tab,
                "highlight": ["div[name='eudr_relevant']", "div[name='eudr_hs_code_id']"],
                "settle": 2000,
            },
            {
                "url": self._form("stock.picking", self.receipt_a.id),
                "name": "04_receptie_dds_furnizor.png",
                "wait": ".o_form_view",
                "click_tab": eudr_tab,
                "highlight": ["div[name='eudr_statement_ids']"],
                "settle": 2000,
            },
            {
                "url": self._form("stock.lot", self.receipt_a.move_line_ids.lot_id.id),
                "name": "05_lot_declaratii.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='eudr_all_statement_ids']"],
                "settle": 2000,
            },
            {
                "url": self._form("stock.picking", self.receipt_missing.id),
                "name": "06_receptie_date_lipsa.png",
                "wait": ".o_form_view",
                "highlight": [".oe_title .badge.text-bg-danger"],
                "settle": 2000,
            },
            {
                "url": self._form("eudr.production.place", self.place.id),
                "name": "07_loc_productie_geojson.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Geolocalizare", "en_US": "Geolocation"},
                "highlight": ["div[name='area_ha']", "div[name='geojson']"],
                "settle": 2500,
            },
            {
                "url": self._form("stock.picking", self.receipt_import.id),
                "name": "08_receptie_operator_locuri.png",
                "wait": ".o_form_view",
                "click_tab": eudr_tab,
                "highlight": ["div[name='eudr_production_place_ids']"],
                "settle": 2000,
            },
            {
                "url": self._form("eudr.statement", self.draft_statement.id),
                "name": "09_declaratie_de_depus.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='reference']", "div[name='verification']", "button[name='action_mark_filed']"],
                "settle": 2000,
            },
            {
                "url": self._form("stock.lot", self.table_lot.id),
                "name": "10_lot_produs_finit.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='eudr_all_statement_ids']"],
                "settle": 2000,
            },
            self.report_shot("stock.report_deliveryslip", self.delivery, "11_aviz_dds.png"),
            self.report_shot("account.report_invoice", self.invoice, "12_factura_dds.png"),
            {
                "url": self._action("deltatech_eudr.eudr_register_action", "deltatech_eudr.menu_eudr_register"),
                "name": "13_registru_eudr.png",
                "wait": ".o_list_view",
                "settle": 2000,
            },
            {
                "url": self._form("eudr.statement", self.dds_a.id),
                "name": "14_declaratie_verificata_traces.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_verify_traces']", "div[name='verify_result']"],
                "settle": 2000,
            },
        ]

    def _gif_steps(self):
        return [
            {
                "goto": self._form("stock.picking", self.receipt_gif.id)
                + f"&menu_id={self.env.ref('stock.menu_stock_root').id}"
            },
            {"caption": "Oak lumber arrives from a Romanian sawmill"},
            {
                "click": ".o_notebook .nav-link:has-text('EUDR')",
                "wait_after": "div[name='eudr_statement_ids']",
                "hold": 800,
            },
            {"caption": "The supplier's DDS numbers go on the receipt"},
            {
                "click": "div[name='eudr_statement_ids'] .o_field_x2many_list_row_add :is(a, button)",
                "wait_after": ".modal .o_create_button",
            },
            {"click": ".modal .o_create_button", "wait_after": ".modal .o_form_view div[name='reference'] input"},
            {"type": "26ROW5N8C1QZ3F", "into": ".modal div[name='reference'] input"},
            {"type": "VNW5N8C1", "into": ".modal div[name='verification'] input"},
            {"click": ".modal .o_form_button_save", "hold": 1200},
            {"caption": "On validation they are attached to the lot"},
            {"click": "button[name='button_validate']", "hold": 2500},
            {"caption": "Delivery slips and invoices print them for the customer"},
            {"goto": self._form("stock.lot", self.table_lot.id), "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_fise(self):  # RO -> folderul capturilor, pentru fișă
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.client.lang = "en_US"  # avizul și factura se tipăresc în limba clientului
        self.capture_screenshots(self._shots(), lang="en_US")

    def test_capture_gif(self):  # pagina Apps e în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
