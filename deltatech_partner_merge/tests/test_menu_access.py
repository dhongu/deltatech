# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestMenuAccess(TransactionCase):
    """#4353: the module's menus are visible with the module's groups alone, without any
    administration right."""

    MENUS = (
        "deltatech_partner_merge.menu_partner_merge_root",
        "deltatech_partner_merge.menu_partner_merge_batch",
        "deltatech_partner_merge.menu_partner_duplicate_scan",
        "deltatech_partner_merge.menu_partner_duplicate_group",
    )

    def _visible(self, user):
        # load_menus is what the web client receives: it drops a menu whose parents are hidden
        visible = self.env["ir.ui.menu"].with_user(user).load_menus(debug=False)
        return {xmlid for xmlid in self.MENUS if self.env.ref(xmlid).id in visible}

    def test_prepare_group_sees_menus(self):
        user = new_test_user(
            self.env,
            login="merge4353_prepare",
            groups="base.group_user,deltatech_partner_merge.group_partner_merge_prepare",
        )
        self.assertEqual(self._visible(user), set(self.MENUS))

    def test_apply_group_sees_menus(self):
        user = new_test_user(
            self.env,
            login="merge4353_apply",
            groups="base.group_user,deltatech_partner_merge.group_partner_merge_apply",
        )
        self.assertEqual(self._visible(user), set(self.MENUS))

    def test_internal_user_without_group_sees_nothing(self):
        user = new_test_user(self.env, login="merge4353_plain", groups="base.group_user")
        self.assertFalse(self._visible(user))
