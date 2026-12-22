# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError

from .github_client import github_internal

# fields that come from process.json: read-only on a Subscriber project (CA4)
PROCESS_SYNCED_FIELDS = {"name", "code", "description", "area_id", "process_group_id", "project_id"}


class BusinessProcess(models.Model):
    _inherit = "business.process"

    github_path = fields.Char(string="GitHub Path", copy=False, readonly=True)
    github_sha = fields.Char(copy=False, readonly=True)
    github_readonly = fields.Boolean(compute="_compute_github_readonly")

    @api.depends("github_path", "project_id.github_role", "project_id.github_repo")
    def _compute_github_readonly(self):
        for process in self:
            process.github_readonly = bool(
                process.github_path and process.project_id and process.project_id.github_role == "subscriber"
            )

    def write(self, vals):
        if not github_internal(self.env) and PROCESS_SYNCED_FIELDS & set(vals):
            locked = self.filtered("github_readonly")
            if locked:
                raise UserError(
                    self.env._(
                        "The process %s is synchronized from GitHub and cannot be changed here.",
                        locked[0].display_name,
                    )
                )
        return super().write(vals)
