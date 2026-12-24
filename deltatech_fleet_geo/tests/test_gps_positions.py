from datetime import datetime

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestGpsPositions(TransactionCase):
    def test_no_connector_returns_empty_list(self):
        """Without a GPS connector a vehicle has no positions."""
        brand = self.env["fleet.vehicle.model.brand"].create({"name": "Test Brand"})
        model = self.env["fleet.vehicle.model"].create({"name": "Test Model", "brand_id": brand.id})
        vehicle = self.env["fleet.vehicle"].create({"model_id": model.id, "license_plate": "TEST-01"})
        positions = vehicle._gps_positions(datetime(2026, 11, 16), datetime(2026, 11, 17))
        self.assertEqual(positions, [])
