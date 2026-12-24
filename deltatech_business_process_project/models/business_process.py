# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class BusinessProcess(models.Model):
    _inherit = "business.process"

    odoo_task_ids = fields.One2many("project.task", "business_process_id", string="Project Tasks")
    count_odoo_tasks = fields.Integer(
        string="Count Project Tasks", compute="_compute_odoo_task_progress", compute_sudo=True
    )
    odoo_task_progress = fields.Float(
        string="Task Progress",
        compute="_compute_odoo_task_progress",
        compute_sudo=True,
        help="Percentage of the process steps whose task is closed. Steps with an archived task are left out. "
        "For a process without steps, the task of the process counts.",
    )

    @api.depends("step_ids", "odoo_task_ids.active", "odoo_task_ids.state", "odoo_task_ids.business_process_step_id")
    def _compute_odoo_task_progress(self):
        for process in self:
            all_tasks = process.with_context(active_test=False).odoo_task_ids
            tasks = all_tasks.filtered("active")
            closed = tasks.filtered("is_closed")
            process.count_odoo_tasks = len(tasks)
            # archiving the task is the way to leave a step out of the project
            steps = process.step_ids - (all_tasks - tasks).business_process_step_id
            if steps:
                done = len(closed.business_process_step_id & steps) / len(steps)
            else:
                done = 1.0 if closed else 0.0
            process.odoo_task_progress = 100.0 * done

    def action_view_odoo_tasks(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("project.action_view_task")
        action.update(
            {
                "name": self.env._("Tasks"),
                "domain": [("business_process_id", "=", self.id)],
                "views": [(False, "list"), (False, "kanban"), (False, "form")],
                "context": {"create": False},
            }
        )
        return action
