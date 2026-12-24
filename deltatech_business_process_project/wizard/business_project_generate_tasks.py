# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError


class BusinessProjectGenerateTasks(models.TransientModel):
    _name = "business.project.generate.tasks"
    _description = "Generate project tasks from business processes"

    project_id = fields.Many2one("business.project", string="Business Project", required=True, readonly=True)
    process_ids = fields.Many2many(
        "business.process",
        string="Processes",
        compute="_compute_process_ids",
        store=True,
        readonly=False,
        domain="[('project_id', '=', project_id), ('state', '!=', 'abandoned')]",
    )

    @api.depends("project_id")
    def _compute_process_ids(self):
        for wizard in self:
            wizard.process_ids = self.env["business.process"].search(
                [("project_id", "=", wizard.project_id.id), ("state", "!=", "abandoned")]
            )

    def action_generate(self):
        self.ensure_one()
        processes = self.process_ids.filtered(lambda p: p.project_id == self.project_id and p.state != "abandoned")
        if not processes:
            raise UserError(self.env._("Select at least one process."))
        self.project_id._generate_odoo_tasks(processes)
        return self.project_id.action_view_odoo_tasks()
