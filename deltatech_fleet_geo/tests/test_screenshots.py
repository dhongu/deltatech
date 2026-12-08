# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Coordonate geografice pentru locațiile și traseele flotei", în RO
# (fișa) și EN (readme/USAGE.md), plus GIF-ul demo EN.
#
# Seedează două locații cu coordonate (sediul din București și un client din Ploiești) și
# traseul dintre ele, cu traseul invers.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_fleet_geo,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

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
        env.flush_all()

        cls.location_action = env.ref("deltatech_fleet.fleet_location_act").id
        cls.route_action = env.ref("deltatech_fleet.fleet_route_act").id

    def _location_url(self):
        return f"action={self.location_action}&id={self.office.id}&model=fleet.location&view_type=form"

    def _route_url(self):
        return f"action={self.route_action}&id={self.route.id}&model=fleet.route&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._location_url(),
                "name": "01_coordonate_locatie.png",
                "wait": ".o_form_view div[name='lat']",
                "highlight": ["div[name='lat']", "div[name='lng']"],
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
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._location_url(), "wait": ".o_form_view div[name='lat']"},
            {
                "caption": "Each fleet location gets a latitude and a longitude",
                "move": "div[name='lng']",
                "hold": 2800,
            },
            {"goto": self._route_url(), "wait": ".o_form_view div[name='from_lat']"},
            {
                "caption": "Routes show the coordinates of their start and end locations",
                "move": "div[name='to_lng']",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
