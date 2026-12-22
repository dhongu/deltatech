from datetime import datetime
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCurrentPositions(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        brand = cls.env["fleet.vehicle.model.brand"].create({"name": "Geo Brand"})
        model = cls.env["fleet.vehicle.model"].create({"name": "Geo Model", "brand_id": brand.id})
        cls.vehicle = cls.env["fleet.vehicle"].create({"model_id": model.id, "license_plate": "GEO-01"})
        cls.other = cls.env["fleet.vehicle"].create({"model_id": model.id, "license_plate": "GEO-02"})

    def _patch(self, positions):
        return patch.object(type(self.vehicle), "_gps_current_positions", lambda vehicles: positions)

    def test_no_connector(self):
        """Without connector there is no position and Get location warns."""
        self.assertEqual(self.vehicle._gps_current_positions(), {})
        action = self.vehicle.action_get_location()
        self.assertEqual(action["params"]["type"], "warning")
        self.assertFalse(self.env["fleet.vehicle.location"].search([("vehicle_id", "=", self.vehicle.id)]))

    def test_only_last_position_kept(self):
        """Get location keeps one row per vehicle, updated with the last position."""
        Location = self.env["fleet.vehicle.location"]
        Location.create({"vehicle_id": self.vehicle.id, "date": datetime(2026, 11, 1), "lat": 1, "lng": 1})
        Location.create({"vehicle_id": self.vehicle.id, "date": datetime(2026, 11, 2), "lat": 2, "lng": 2})
        moment = datetime(2026, 12, 8, 7, 30)
        with self._patch({self.vehicle.id: (46.56, 26.91, moment, 42.0)}):
            action = (self.vehicle | self.other).action_get_location()
        self.assertEqual(action["params"]["type"], "success")
        location = Location.search([("vehicle_id", "=", self.vehicle.id)])
        self.assertEqual(len(location), 1)
        self.assertRecordValues(location, [{"lat": 46.56, "lng": 26.91, "date": moment, "speed": 42.0}])
        self.assertFalse(Location.search([("vehicle_id", "=", self.other.id)]))
        with self._patch({self.vehicle.id: (46.57, 26.92, datetime(2026, 12, 8, 7, 35), 0.0)}):
            self.vehicle._gps_update_locations()
        self.assertEqual(Location.search_count([("vehicle_id", "=", self.vehicle.id)]), 1)
        self.assertEqual(location.lat, 46.57)
