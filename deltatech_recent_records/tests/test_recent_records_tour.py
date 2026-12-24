# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestRecentRecordsTour(HttpCase):
    def test_recent_records_tour(self):
        """CA1–CA4, CA6: history, open, pin, clear, Ctrl+K, dialogs left out."""
        parent = self.env["res.partner"].create({"name": "Recent Company", "is_company": True})
        self.env["res.partner"].create(
            [
                {"name": "Recent Alpha", "is_company": True},
                {"name": "Recent Beta", "is_company": True},
                {"name": "Recent Child", "parent_id": parent.id},
            ]
        )
        action = self.env["ir.actions.act_window"].create(
            {
                "name": "Recent Partners",
                "res_model": "res.partner",
                "view_mode": "list,form",
                "domain": "[('name', 'like', 'Recent ')]",
                "path": "deltatech-recent-tour",
            }
        )
        self.start_tour(f"/odoo/{action.path}", "deltatech_recent_records_tour", login="admin")
        admin = self.env.ref("base.user_admin")
        rows = self.env["deltatech.recent.record"].search([("user_id", "=", admin.id)])
        names = self.env["res.partner"].browse(rows.mapped("res_id")).mapped("name")
        self.assertNotIn("Recent Child", names, "Records opened in dialogs are left out")
