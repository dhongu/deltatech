# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestGridTablePreference(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_a = new_test_user(cls.env, login="grid_a", groups="base.group_user")
        cls.user_b = new_test_user(cls.env, login="grid_b", groups="base.group_user")
        cls.Pref = cls.env["deltatech.grid.table.preference"]

    def test_no_preference(self):
        """CA8: without a saved preference the view default applies (the method returns False)."""
        self.assertFalse(self.Pref.with_user(self.user_a).get_grid_preference("res.partner,0"))

    def test_set_and_get(self):
        """CA7: the grid mode and the frozen columns are saved for the user and the view."""
        pref = self.Pref.with_user(self.user_a)
        pref.set_grid_preference("res.partner,12", {"grid_enabled": True})
        result = pref.set_grid_preference("res.partner,12", {"frozen_columns": 2})
        self.assertEqual(result, {"grid_enabled": True, "frozen_columns": 2})
        self.assertEqual(pref.get_grid_preference("res.partner,12"), {"grid_enabled": True, "frozen_columns": 2})
        # another view of the same model keeps its own preference
        self.assertFalse(pref.get_grid_preference("res.partner,13"))
        self.assertEqual(self.Pref.search_count([("view_key", "=", "res.partner,12")]), 1)

    def test_frozen_columns_clamped(self):
        """CA6: the number of frozen columns stays between 0 and 5; unknown keys are ignored."""
        pref = self.Pref.with_user(self.user_a)
        self.assertEqual(pref.set_grid_preference("k", {"frozen_columns": 9})["frozen_columns"], 5)
        self.assertEqual(pref.set_grid_preference("k", {"frozen_columns": -3})["frozen_columns"], 0)
        pref.set_grid_preference("k", {"user_id": self.user_b.id, "grid_enabled": 1})
        record = self.Pref.search([("view_key", "=", "k")])
        self.assertEqual(record.user_id, self.user_a)
        self.assertTrue(record.grid_enabled)

    def test_preferences_are_personal(self):
        """CA7: another user does not see and cannot change the preference of a user."""
        self.Pref.with_user(self.user_a).set_grid_preference("res.partner,12", {"grid_enabled": True})
        pref_b = self.Pref.with_user(self.user_b)
        self.assertFalse(pref_b.get_grid_preference("res.partner,12"))
        self.assertFalse(pref_b.search([]))
        record_a = self.Pref.search([("user_id", "=", self.user_a.id)])
        with self.assertRaises(AccessError):
            record_a.with_user(self.user_b).write({"grid_enabled": False})
        with self.assertRaises(AccessError):
            pref_b.create({"user_id": self.user_a.id, "view_key": "x"})
        # user B gets their own row for the same view
        pref_b.set_grid_preference("res.partner,12", {"frozen_columns": 1})
        self.assertEqual(
            self.Pref.with_user(self.user_a).get_grid_preference("res.partner,12"),
            {"grid_enabled": True, "frozen_columns": 0},
        )

    def test_user_deleted(self):
        """Edge case: deleting a user deletes their preferences."""
        self.Pref.with_user(self.user_a).set_grid_preference("k", {"grid_enabled": True})
        self.user_a.unlink()
        self.assertFalse(self.Pref.search([("view_key", "=", "k")]))
