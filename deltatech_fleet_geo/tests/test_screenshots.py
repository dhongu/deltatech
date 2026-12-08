# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Coordonate geografice pentru locațiile și traseele flotei", în RO
# (fișa) și EN (readme/USAGE.md), plus GIF-ul demo EN.
#
# Seedează două locații cu coordonate (sediul din București și un client din Ploiești), traseul
# dintre ele cu traseul invers și două vehicule: unul urmărit de un conector GPS simulat (poziția
# lui e preluată cu „Preia locația”), celălalt fără conector (butonul afișează avertismentul).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_fleet_geo,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest
from datetime import datetime
from unittest.mock import patch

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestFleetGeoScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_fleet_geo"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        # locațiile și traseele se deschid doar cu rolul Manager Flotă
        env.ref("base.user_admin").write({"group_ids": [(4, env.ref("fleet.fleet_group_manager").id)]})

        cls.office = env["fleet.location"].create({"name": "București - sediu", "lat": 44.426765, "lng": 26.102537})
        customer = env["fleet.location"].create(
            {"name": "Ploiești - client", "type": "1", "lat": 44.936664, "lng": 26.013609}
        )
        cls.route = env["fleet.route"].create(
            {"from_loc_id": cls.office.id, "to_loc_id": customer.id, "distance": 60, "duration": 1.0}
        )
        cls.route.button_create_reverse()

        brand = env["fleet.vehicle.model.brand"].create({"name": "Dacia"})
        model = env["fleet.vehicle.model"].create({"name": "Logan Van", "brand_id": brand.id})
        cls.tracked = env["fleet.vehicle"].create({"model_id": model.id, "license_plate": "B-101-TBT"})
        cls.untracked = env["fleet.vehicle"].create({"model_id": model.id, "license_plate": "B-202-TBT"})
        # conector GPS simulat: dă poziția curentă doar pentru vehiculul urmărit
        position = (44.936664, 26.013609, datetime(2026, 12, 8, 7, 30), 42.0)

        def current_positions(vehicles):
            return {vehicle.id: position for vehicle in vehicles if vehicle == cls.tracked}

        with patch.object(type(env["fleet.vehicle"]), "_gps_current_positions", current_positions):
            cls.tracked.action_get_location()
        env.flush_all()

        cls.location_action = env.ref("deltatech_fleet.fleet_location_act").id
        cls.route_action = env.ref("deltatech_fleet.fleet_route_act").id
        cls.vehicle_location_action = env.ref("deltatech_fleet.fleet_vehicle_location_act").id

    def _location_url(self):
        return f"action={self.location_action}&model=fleet.location&view_type=list"

    def _vehicle_url(self):
        return f"model=fleet.vehicle&id={self.untracked.id}&view_type=form"

    def _vehicle_location_url(self):
        return f"action={self.vehicle_location_action}&model=fleet.vehicle.location&view_type=list"

    def _route_url(self):
        return f"action={self.route_action}&id={self.route.id}&model=fleet.route&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._location_url(),
                "name": "01_coordonate_locatie.png",
                "wait": ".o_list_view th[data-name='lat']",
                "highlight": ["th[data-name='lat']", "th[data-name='lng']"],
            },
            {
                "url": self._route_url(),
                "name": "02_coordonate_traseu.png",
                "wait": ".o_form_view div[name='from_lat']",
                "highlight": [
                    "div[name='from_loc_id']",
                    "div[name='from_lat']",
                    "div[name='from_lng']",
                    "div[name='to_loc_id']",
                    "div[name='to_lat']",
                    "div[name='to_lng']",
                ],
            },
            {
                "url": self._vehicle_url(),
                "name": "03_preia_locatia_fara_conector.png",
                "wait": ".o_form_view button[name='action_get_location']",
                "click_btn": "button[name='action_get_location']",
                "wait_after": ".o_notification",
                "highlight": ["button[name='action_get_location']", ".o_notification"],
            },
            {
                "url": self._vehicle_location_url(),
                "name": "04_locatii_vehicule.png",
                "wait": ".o_list_view .o_group_header",
                "click_btn": ".o_group_header",
                "wait_after": ".o_data_row",
                "highlight": ["th[data-name='lat']", "th[data-name='lng']", "th[data-name='speed']"],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._location_url(), "wait": ".o_list_view th[data-name='lat']"},
            {
                "caption": "Each fleet location gets a latitude and a longitude",
                "move": "th[data-name='lng']",
                "hold": 2800,
            },
            {"goto": self._route_url(), "wait": ".o_form_view div[name='from_lat']"},
            {
                "caption": "Routes show the coordinates of their start and end locations",
                "move": "div[name='to_lng']",
                "hold": 3000,
            },
            {"goto": self._vehicle_url(), "wait": ".o_form_view button[name='action_get_location']"},
            {
                "caption": "Get location asks the GPS connectors for the current position",
                "click": "button[name='action_get_location']",
                "wait_after": ".o_notification",
                "hold": 3000,
            },
            {"goto": self._vehicle_location_url(), "wait": ".o_list_view .o_group_header"},
            {
                "caption": "Vehicle Location keeps the last position of each vehicle",
                "click": ".o_group_header",
                "wait_after": ".o_data_row",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
