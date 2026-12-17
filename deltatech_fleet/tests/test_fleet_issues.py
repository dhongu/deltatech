# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import FleetCommon


@tagged("post_install", "-at_install")
class TestFleetIssues(FleetCommon):
    def test_sheet_totals_follow_route_and_fuel_edits(self):
        sheet = self._sheet()
        route = self._route_log(sheet, 10, 8)
        fuel = self._fuel_log(20, self.day.replace(hour=9))
        fuel.map_sheet_id = sheet
        self.assertEqual(sheet.distance_total, 10)
        self.assertEqual(sheet.liter_total, 20)
        route.distance = 20
        fuel.write({"liter": 30, "amount": 225})
        self.env.invalidate_all()
        self.assertEqual(sheet.distance_total, 20)
        self.assertEqual(sheet.norm_cons, route.norm_cons)
        self.assertEqual(sheet.liter_total, 30)
        self.assertEqual(sheet.amount_total, 225)

    def test_reservoir_level_checks_vehicle_access(self):
        company_b = self.env["res.company"].create({"name": "Company B"})
        vehicle_b = (
            self.env["fleet.vehicle"]
            .with_company(company_b)
            .create({"model_id": self.vehicle.model_id.id, "license_plate": "B-03-TST", "company_id": company_b.id})
        )
        user = self.env["res.users"].create(
            {
                "name": "Fleet A",
                "login": "fleet_a_user",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, self.env.company.ids)],
                "group_ids": [(6, 0, [self.env.ref("fleet.fleet_group_user").id])],
            }
        )
        Level = self.env["fleet.reservoir.level"].with_user(user)
        self.assertEqual(Level.get_level(self.vehicle.id), 0)
        with self.assertRaises(AccessError):
            Level.get_level(vehicle_b.id)
        with self.assertRaises(AccessError):
            Level.get_level_to(vehicle_b.with_user(user), self.day)

    def test_cost_report_rows_have_distinct_ids(self):
        self._fuel_log(10, self.day)
        self.env["fleet.vehicle.log.services"].create(
            {
                "vehicle_id": self.vehicle.id,
                "service_type_id": self.fuel_type.id,
                "amount": 100,
                "date_from": "2026-01-10",
            }
        )
        self.env["fleet.vehicle.log.services"].create(
            {
                "vehicle_id": self.vehicle.id,
                "service_type_id": self.fuel_type.id,
                "amount": 50,
                "date_from": "2026-02-10",
            }
        )
        report = self.env["fleet.vehicle.cost.report"]
        rows = report.search([("vehicle_id", "=", self.vehicle.id), ("cost", "!=", 0)])
        self.assertGreaterEqual(len(rows), 2)
        self.assertEqual(len(set(rows.ids)), len(rows))
        costs = {r.date_start.month: r.cost for r in rows if r.date_start.year == 2026 and r.date_start.month in (1, 2)}
        self.assertEqual(costs, {1: 100, 2: 50})
