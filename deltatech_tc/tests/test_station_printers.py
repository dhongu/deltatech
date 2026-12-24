import json

from odoo.exceptions import AccessError
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger

LOGGER = "odoo.addons.deltatech_tc.models.deltatech_tc_station_printer"
ZEBRA = {"uid": "net:192.168.1.50:9100", "name": "Dispatch", "type": "network", "zpl": True, "pdf": False}
LASER = {"uid": "sys:HP LaserJet", "name": "HP LaserJet", "type": "system", "zpl": False, "pdf": True}


@tagged("post_install", "-at_install")
class TestStationPrinters(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.station = cls.env["deltatech.tc.station"].create({"name": "Warehouse PC"})

    def _uids(self):
        return set(self.station.printer_ids.mapped("uid"))

    def test_heartbeat_stores_printers(self):
        res = self.url_open(
            "/tc/heartbeat",
            data=json.dumps({"printers": [ZEBRA, LASER]}).encode(),
            headers={"Content-Type": "application/json", "X-Station-Key": self.station.api_key},
        )
        self.assertEqual(res.status_code, 200)
        self.station.invalidate_recordset()
        self.assertRecordValues(
            self.station.printer_ids.sorted("uid"),
            [
                {"uid": ZEBRA["uid"], "name": "Dispatch", "connection": "network", "zpl": True, "pdf": False},
                {"uid": LASER["uid"], "name": "HP LaserJet", "connection": "system", "zpl": False, "pdf": True},
            ],
        )

    def test_missing_key_keeps_the_list_and_empty_clears_it(self):
        self.station._touch({"printers": [ZEBRA, LASER]})
        self.station._touch({"version": "2.0.0"})
        self.station._touch()
        self.assertEqual(self._uids(), {ZEBRA["uid"], LASER["uid"]})
        self.station._touch({"printers": []})
        self.assertFalse(self.station.printer_ids)

    def test_sync_touches_only_what_changed(self):
        self.station._touch({"printers": [ZEBRA, LASER]})
        zebra = self.station.printer_ids.filtered("zpl")
        self.station._touch({"printers": [dict(ZEBRA, name="Receiving")]})
        self.assertEqual(self.station.printer_ids, zebra, "a known printer keeps its record")
        self.assertEqual(zebra.name, "Receiving")

    def test_same_list_does_not_write(self):
        self.station._touch({"printers": [ZEBRA, LASER]})
        self.env.flush_all()
        self.station.printer_ids.mapped("uid")
        with self.assertQueryCount(0):
            self.station._touch({"printers": [LASER, ZEBRA]})
            self.env.flush_all()

    @mute_logger(LOGGER)
    def test_unusable_entries_are_ignored(self):
        bad = [
            None,
            "sys:HP",
            {},
            dict(LASER, uid=5),
            dict(LASER, uid="HP LaserJet"),
            dict(LASER, uid="sys: "),
            dict(LASER, uid="sys:" + "x" * 300),
            dict(LASER, uid="sys:HP\x00"),
            dict(LASER, name=""),
            dict(LASER, name="x" * 300),
            dict(LASER, type="network"),
            dict(LASER, type=["system"]),
            dict(LASER, pdf="yes"),
            dict(ZEBRA, uid="net:192.168.1.50"),
            dict(ZEBRA, uid="net::9100"),
            dict(ZEBRA, uid="net:192.168.1.50:0"),
            dict(ZEBRA, uid="net:192.168.1.50:70000"),
            dict(ZEBRA, uid="net:192.168.1.50:abc"),
        ]
        for entry in bad:
            with self.subTest(entry=entry):
                self.assertIsNone(self.env["deltatech.tc.station.printer"]._printer_vals(entry))
        self.station._touch({"printers": bad + [ZEBRA, dict(ZEBRA, name="Twice")]})
        self.assertEqual(self._uids(), {ZEBRA["uid"]})
        self.assertEqual(self.station.printer_ids.name, "Dispatch", "the first of two duplicates wins")

    @mute_logger(LOGGER)
    def test_garbage_list_keeps_the_previous_one(self):
        self.station._touch({"printers": [ZEBRA]})
        for garbage in (None, "x", {"uid": "sys:HP"}, 3, [1, 2]):
            with self.subTest(garbage=garbage):
                self.station._touch({"printers": garbage})
                self.assertEqual(self._uids(), {ZEBRA["uid"]})

    @mute_logger(LOGGER)
    def test_number_of_printers_is_bounded(self):
        Printer = self.env["deltatech.tc.station.printer"]
        many = [dict(LASER, uid=f"sys:P{i}", name=f"P{i}") for i in range(Printer._MAX_PRINTERS + 5)]
        self.station._touch({"printers": many})
        self.assertEqual(len(self.station.printer_ids), Printer._MAX_PRINTERS)

    def test_access(self):
        """Nobody edits the reported printers, and another company does not see them."""
        self.station._touch({"printers": [ZEBRA]})
        manager = new_test_user(self.env, login="tc_manager", groups="deltatech_tc.group_deltatech_tc_manager")
        printer = self.station.printer_ids.with_user(manager)
        self.assertEqual(printer.name, "Dispatch")
        with self.assertRaises(AccessError):
            printer.write({"name": "x"})
        other = self.env["res.company"].create({"name": "Other company"})
        self.station.company_id = other
        self.assertFalse(printer.search([("id", "=", printer.id)]))

    def test_deleting_the_station_deletes_its_printers(self):
        self.station._touch({"printers": [ZEBRA]})
        printer = self.station.printer_ids
        self.station.unlink()
        self.assertFalse(printer.exists())
