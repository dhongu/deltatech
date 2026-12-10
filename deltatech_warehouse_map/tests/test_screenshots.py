# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Harta depozitului" — generate în timpul testelor, pe compania
# „Demo Logistică SRL" în RON: în RO pentru fișă și în EN (static/description/en/) pentru
# readme/USAGE.md.
#
# Seedează în Depozit central zona Zona A cu rafturile Raft A1 (celulele A1-1, A1-2, A1-3) și
# Raft A2 (celulele A2-1, A2-2), cu capacitate 10 pe celulă și stocuri care dau toate cele trei
# culori de ocupare.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_warehouse_map,deltatech_doc_screenshots \
#       --test-tags=/deltatech_warehouse_map:TestWarehouseMapScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MAP_READY = ".o_map_page"
OPEN_MAP_BUTTON = ".o_form_view button[name='action_open_map']"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestWarehouseMapScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_warehouse_map"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Logistică SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "group_ids": [Command.link(env.ref("stock.group_stock_multi_locations").id)],
            }
        )

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        cls.stock = warehouse.lot_stock_id

        Location = env["stock.location"]

        def location(name, parent, capacity=0):
            return Location.create({"name": name, "location_id": parent.id, "max_products_leaf": capacity})

        zone = location("Zona A", cls.stock)
        rack_a1 = location("Raft A1", zone)
        rack_a2 = location("Raft A2", zone)
        cls.zone = zone
        cls.cell_a11 = location("A1-1", rack_a1, 10)
        cell_a12 = location("A1-2", rack_a1, 10)
        cell_a13 = location("A1-3", rack_a1, 10)
        cell_a21 = location("A2-1", rack_a2, 10)
        location("A2-2", rack_a2, 10)

        def product(name_ro, name_en, code):
            prod = env["product.product"].create({"name": name_ro, "default_code": code, "is_storable": True})
            prod.product_tmpl_id.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
            return prod

        paint = product("Vopsea lavabilă albă 15 L", "White emulsion paint 15 L", "VL-15")
        primer = product("Amorsă acrilică 5 L", "Acrylic primer 5 L", "AM-05")
        roller = product("Trafalet 25 cm", "Paint roller 25 cm", "TR-25")

        Quant = env["stock.quant"]
        # A1-1 plină (100%, roșu), A1-2 70% (galben), A1-3 20% (verde), A2-1 50% (verde), A2-2 goală
        Quant._update_available_quantity(paint, cls.cell_a11, 6)
        Quant._update_available_quantity(primer, cls.cell_a11, 4)
        Quant._update_available_quantity(paint, cell_a12, 7)
        Quant._update_available_quantity(roller, cell_a13, 2)
        Quant._update_available_quantity(roller, cell_a21, 5)
        env.flush_all()

    def _location_form(self, location):
        action = self.env.ref("stock.action_location_form")
        menu = self.env.ref("stock.menu_action_location_form")
        return f"action={action.id}&menu_id={menu.id}&model=stock.location&view_type=form&id={location.id}"

    def _shots(self):
        return [
            {
                "url": self._location_form(self.stock),
                "name": "01_locatie_buton_harta.png",
                "wait": OPEN_MAP_BUTTON,
                "timeout": 60000,
                "highlight": [OPEN_MAP_BUTTON],
            },
            {
                "path": f"/deltatech/warehouse_map/location/{self.stock.id}",
                "name": "02_harta_depozit.png",
                "wait": MAP_READY,
                "full": True,
            },
            {
                "path": f"/deltatech/warehouse_map/location_open_quants/{self.zone.id}",
                "name": "03_stoc_curent_locatie.png",
                "wait": ".o_list_view .o_group_name",
                "timeout": 60000,
            },
            {
                "path": f"/deltatech/warehouse_map/location/{self.cell_a11.id}",
                "name": "04_produse_celula.png",
                "wait": MAP_READY,
                "full": True,
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True, lang="ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
