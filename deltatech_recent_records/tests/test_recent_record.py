# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged

from ..models import recent_record


@tagged("post_install", "-at_install")
class TestRecentRecord(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, "recent_user", groups="base.group_user,base.group_partner_manager")
        cls.other = new_test_user(cls.env, "recent_other", groups="base.group_user")
        cls.Recent = cls.env["deltatech.recent.record"].with_user(cls.user)
        cls.partners = cls.env["res.partner"].create([{"name": f"Recent {i}"} for i in range(4)])

    def _names(self, recent=None):
        return [row["name"] for row in (recent or self.Recent).get_recent()]

    def test_visit_order(self):
        """CA1: the last visit is first, a second visit does not duplicate the record."""
        for partner in self.partners[:3]:
            self.assertTrue(self.Recent.record_visit("res.partner", partner.id))
        self.assertEqual(self._names(), ["Recent 2", "Recent 1", "Recent 0"])
        self.Recent.record_visit("res.partner", self.partners[0].id)
        self.assertEqual(self._names(), ["Recent 0", "Recent 2", "Recent 1"])
        row = self.Recent.get_recent()[0]
        self.assertEqual(row["model_name"], self.env["ir.model"]._get("res.partner").name)
        self.assertTrue(row["is_avatar"])

    def test_current_name(self):
        """CA1: a renamed record shows its current name."""
        self.Recent.record_visit("res.partner", self.partners[0].id)
        self.partners[0].name = "Renamed"
        self.assertEqual(self._names(), ["Renamed"])

    def test_pin_and_clear(self):
        """CA3: clearing the history keeps the pinned records."""
        for partner in self.partners:
            self.Recent.record_visit("res.partner", partner.id)
        pinned = self.Recent.search([("res_id", "=", self.partners[1].id)])
        pinned.toggle_pin()
        self.Recent.clear_history()
        self.assertEqual(self._names(), ["Recent 1"])
        pinned.toggle_pin()
        self.assertFalse(self.Recent.get_recent()[0]["pin_date"])

    def test_private_history(self):
        """CA5: nobody reads another user's history, not even an administrator."""
        self.Recent.record_visit("res.partner", self.partners[0].id)
        row = self.Recent.search([])
        for user in (self.other, self.env.ref("base.user_admin")):
            recent = self.env["deltatech.recent.record"].with_user(user)
            self.assertFalse(recent.get_recent())
            self.assertFalse(recent.search([("user_id", "=", self.user.id)]))
            with self.assertRaises(AccessError):
                row.with_user(user).toggle_pin()

    def test_lost_access_and_deleted(self):
        """CA5: unreadable records are hidden, deleted ones are forgotten."""
        self.Recent.record_visit("res.partner", self.partners[0].id)
        self.Recent.record_visit("res.partner", self.partners[1].id)
        self.env["ir.access"].create(
            {
                "name": "Hide Recent 0",
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "operation": "crud",
                "domain": f"[('id', '!=', {self.partners[0].id})]",
            }
        )
        self.assertEqual(self._names(), ["Recent 1"])
        self.assertEqual(self.Recent.search_count([]), 2, "Hidden, not forgotten")
        self.partners[1].unlink()
        self.assertFalse(self.Recent.get_recent())
        self.assertEqual(self.Recent.search([]).res_id, self.partners[0].id)

    def test_not_remembered(self):
        """CA6: wizards, unknown models, missing and unreadable records are refused."""
        self.assertFalse(self.Recent.record_visit("res.config.settings", 1))
        self.assertFalse(self.Recent.record_visit("no.such.model", 1))
        self.assertFalse(self.Recent.record_visit("res.partner", 0))
        self.assertFalse(
            self.Recent.record_visit("ir.config_parameter", self.env["ir.config_parameter"].search([])[0].id)
        )
        self.assertFalse(self.Recent.search([]))

    def test_history_size(self):
        """CA7: only the oldest unpinned records are dropped."""
        self.patch(recent_record, "HISTORY_SIZE", 2)
        self.Recent.record_visit("res.partner", self.partners[0].id)
        self.Recent.search([]).toggle_pin()
        for partner in self.partners[1:]:
            self.Recent.record_visit("res.partner", partner.id)
        self.assertEqual(self._names(), ["Recent 3", "Recent 2", "Recent 0"])
