# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import json
import re

from odoo import api, fields, models
from odoo.exceptions import UserError

from .github_client import GithubError, github_internal

TEST_SYNCED_FIELDS = {"name", "process_id", "scope", "state", "tester_id", "date_start", "date_end", "test_step_ids"}


class BusinessProcessTest(models.Model):
    _inherit = "business.process.test"

    github_path = fields.Char(string="GitHub Path", copy=False, readonly=True)
    github_sha = fields.Char(copy=False, readonly=True)
    github_readonly = fields.Boolean(compute="_compute_github_readonly")

    @api.depends("github_path", "process_id.project_id.github_role")
    def _compute_github_readonly(self):
        for test in self:
            test.github_readonly = bool(test.github_path and test.process_id.project_id.github_role == "publisher")

    def write(self, vals):
        if not github_internal(self.env) and TEST_SYNCED_FIELDS & set(vals):
            locked = self.filtered("github_readonly")
            if locked:
                raise UserError(
                    self.env._(
                        "The test %s comes from the customer through GitHub and cannot be changed here.",
                        locked[0].display_name,
                    )
                )
        return super().write(vals)

    def action_done(self):
        res = super().action_done()
        for test in self:
            project = test.process_id.project_id
            if test.scope == "user_acceptance" and project._github_is_subscriber():
                self.env["business.github.outbox"]._enqueue(project, test, "test_write")
        return res

    # ------------------------------------------------------------------ outbox
    def _github_file_content(self):
        self.ensure_one()
        data = {
            "process_code": self.process_id.code,
            "process": self.process_id.name,
            "name": self.name,
            "scope": self.scope,
            "state": self.state,
            "tester": self.tester_id.name or "",
            "date_start": self.date_start,
            "date_end": self.date_end,
            "steps": [
                {
                    "step_code": step_test.step_id.github_key or step_test.step_id.code,
                    "step": step_test.step_id.name,
                    "result": step_test.result,
                    "observation": step_test.observation or "",
                    "data_used": step_test.data_used or "",
                    "data_result": step_test.data_result or "",
                    "date_start": step_test.date_start,
                    "date_end": step_test.date_end,
                    "responsible": step_test.responsible_id.name or "",
                }
                for step_test in self.test_step_ids.sorted(lambda s: (s.step_id.sequence, s.step_id.id))
            ],
        }
        return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n").encode()

    def _github_default_path(self):
        uuid8 = (self.env["ir.config_parameter"].sudo().get_param("database.uuid") or "")[:8]
        project = self.process_id.project_id
        prefix = re.sub(r"[^\w.-]+", "_", project.code or str(project.id))
        return f"tests/{prefix}-{uuid8}-{self.id}.json"

    def _github_send_test_write(self, client, outbox):
        """Write the test file (CA6); the same path is updated on each close (CA7)."""
        self.ensure_one()
        project = outbox.project_id
        branch = project.github_branch or "main"
        path = self.github_path or self._github_default_path()
        content = self._github_file_content()
        message = f"UAT test {self.name} ({self.state})"
        sha = self.github_sha or client.get_file_sha(path, branch)
        try:
            new_sha = client.put_file(path, content, message, branch, sha=sha)
        except GithubError as exc:
            if exc.status not in (409, 422):
                raise
            # the file changed in the meantime (or our sha is stale): reload it and retry once
            new_sha = client.put_file(path, content, message, branch, sha=client.get_file_sha(path, branch))
        self.write({"github_path": path, "github_sha": new_sha})
