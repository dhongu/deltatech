# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from markupsafe import Markup

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import is_html_empty, plaintext2html


class BusinessProject(models.Model):
    _inherit = "business.project"

    odoo_project_id = fields.Many2one(
        "project.project",
        string="Odoo Project",
        ondelete="set null",
        index="btree_not_null",
        copy=False,
        readonly=True,
        help="Project generated from the processes and steps of this business project.",
    )
    count_odoo_tasks = fields.Integer(string="Tasks", compute="_compute_count_odoo_tasks", compute_sudo=True)
    can_generate_tasks = fields.Boolean(compute="_compute_can_generate_tasks")

    @api.depends("odoo_project_id.task_ids")
    def _compute_count_odoo_tasks(self):
        groups = self.env["project.task"]._read_group(
            [("project_id", "in", self.odoo_project_id.ids)], ["project_id"], ["__count"]
        )
        counts = {project.id: count for project, count in groups}
        for project in self:
            project.count_odoo_tasks = counts.get(project.odoo_project_id.id, 0)

    @api.depends_context("uid")
    def _compute_can_generate_tasks(self):
        self.can_generate_tasks = self._user_can_generate_tasks()

    @api.model
    def _user_can_generate_tasks(self):
        user = self.env.user
        return user.has_group("deltatech_business_process.group_business_process_manager") and user.has_group(
            "project.group_project_manager"
        )

    def action_generate_tasks(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Generate Project Tasks"),
            "res_model": "business.project.generate.tasks",
            "view_mode": "form",
            "target": "new",
            "context": {"default_project_id": self.id},
        }

    def action_view_odoo_tasks(self):
        self.ensure_one()
        return self.odoo_project_id.action_view_tasks()

    def _get_task_user(self, partner):
        """Active internal user of ``partner`` who can work in the company of the project."""
        self.ensure_one()
        users = partner.sudo().user_ids.filtered(lambda user: user.active and not user.share)
        if self.company_id:
            users = users.filtered(lambda user: self.company_id in user.company_ids)
        return users[:1]

    def _prepare_odoo_project_vals(self):
        self.ensure_one()
        manager = self._get_task_user(self.project_manager_id) or self.env.user
        return {
            "name": self.name,
            "partner_id": self.customer_id.id,
            "company_id": self.company_id.id,
            "user_id": manager.id,
            "date_start": self.date_start,
            "date": self.date_go_live,
            # the default visibility would invite the customer to the internal tasks
            "privacy_visibility": "employees",
            # without stages, the kanban view hides all the tasks in a folded column
            "type_ids": [
                Command.create({"name": self.env._("To Do"), "sequence": 10}),
                Command.create({"name": self.env._("In Progress"), "sequence": 20}),
                Command.create({"name": self.env._("Done"), "sequence": 30, "fold": True}),
            ],
        }

    def _prepare_process_task_vals(self, process, sequence):
        self.ensure_one()
        return {
            "name": process.display_name,
            "project_id": self.odoo_project_id.id,
            "sequence": sequence,
            "description": process.description,
            "allocated_hours": process.duration_for_completion,
            "user_ids": [Command.set(self._get_task_user(process.responsible_id).ids)],
            "business_process_id": process.id,
        }

    def _prepare_step_task_vals(self, step, parent, sequence):
        self.ensure_one()
        description = Markup()
        if step.description:
            description += plaintext2html(step.description)
        if not is_html_empty(step.details):
            description += step.details
        user = self._get_task_user(step.responsible_id) or self._get_task_user(step.process_id.responsible_id)
        return {
            "name": step.name,
            "project_id": parent.project_id.id,
            "parent_id": parent.id,
            "sequence": sequence,
            "description": description,
            "user_ids": [Command.set(user.ids)],
            "business_process_id": step.process_id.id,
            "business_process_step_id": step.id,
        }

    def _generate_odoo_tasks(self, processes):
        """Create the missing tasks for ``processes``; the existing ones are left untouched."""
        self.ensure_one()
        if not self._user_can_generate_tasks():
            raise UserError(
                self.env._("Only a Business Admin who is also a Project Administrator can generate the project tasks.")
            )
        # two users confirming at the same time would create every task twice
        self.lock_for_update()
        # one assignment notification per task would flood the team
        silent = self.with_context(mail_auto_subscribe_no_notify=True).env
        if not self.odoo_project_id:
            project = silent["project.project"].create(self._prepare_odoo_project_vals())
            self.odoo_project_id = project.id

        Task = silent["project.task"]
        # an archived task still counts as generated
        existing = Task.with_context(active_test=False).search([("business_process_id", "in", processes.ids)])
        step_tasks = existing.filtered("business_process_step_id")
        task_by_process = {task.business_process_id: task for task in existing - step_tasks}
        generated_steps = step_tasks.business_process_step_id

        processes = processes.sorted(lambda p: (p.area_id.name or "", p.code or "", p.id))
        missing, vals_list = [], []
        for sequence, process in enumerate(processes, start=1):
            if process not in task_by_process:
                missing.append(process)
                vals_list.append(self._prepare_process_task_vals(process, sequence * 10))
        task_by_process.update(zip(missing, Task.create(vals_list), strict=True))

        vals_list = []
        for process in processes:
            for sequence, step in enumerate(process.step_ids.sorted(), start=1):
                if step not in generated_steps:
                    vals_list.append(self._prepare_step_task_vals(step, task_by_process[process], sequence * 10))
        Task.create(vals_list)
        return self.odoo_project_id
