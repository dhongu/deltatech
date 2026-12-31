# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.modules.neutralize import get_neutralization_queries
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestNeutralize(TransactionCase):
    def test_copy_never_writes_in_the_repository(self):
        """A neutralized copy (Odoo.sh staging) has no token and no pending write."""
        project = self.env["business.project"].create(
            {
                "name": "Customer implementation",
                "github_repo": "terrabit/customer-impl",
                "github_token": "github_pat_test",
                "github_sync_state": "ok",
            }
        )
        self.env["business.github.outbox"].create(
            {
                "project_id": project.id,
                "res_model": "business.project",
                "res_id": project.id,
                "operation": "issue_update",
                "request_key": "x",
            }
        )
        self.env.flush_all()
        for query in get_neutralization_queries(["deltatech_business_process_github"]):
            self.env.cr.execute(query)
        self.env.invalidate_all()
        self.assertFalse(project.github_token)
        self.assertEqual(project.github_sync_state, "not_connected")
        self.assertFalse(self.env["business.github.outbox"].search([]))
