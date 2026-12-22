# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError

from .github_client import github_internal

STEP_SYNCED_FIELDS = {"name", "code", "description", "details", "sequence", "process_id"}


class BusinessProcessStep(models.Model):
    _inherit = "business.process.step"

    active = fields.Boolean(default=True)
    github_key = fields.Char(
        string="GitHub Key",
        copy=False,
        readonly=True,
        help="Code of the step in the source process.json.",
    )
    github_readonly = fields.Boolean(compute="_compute_github_readonly")

    @api.depends("github_key", "process_id.github_readonly")
    def _compute_github_readonly(self):
        for step in self:
            step.github_readonly = bool(step.github_key and step.process_id.github_readonly)

    def write(self, vals):
        if not github_internal(self.env) and STEP_SYNCED_FIELDS & set(vals):
            locked = self.filtered("github_readonly")
            if locked:
                raise UserError(
                    self.env._(
                        "The step %s is synchronized from GitHub and cannot be changed here.",
                        locked[0].display_name,
                    )
                )
        return super().write(vals)
