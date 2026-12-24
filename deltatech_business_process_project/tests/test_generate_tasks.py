# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, new_test_user, tagged
from odoo.tests.common import TransactionCase

BUSINESS_ADMIN = "deltatech_business_process.group_business_process_manager"
PROJECT_ADMIN = "project.group_project_manager"


@tagged("post_install", "-at_install")
class TestGenerateTasks(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.consultant = new_test_user(
            cls.env, login="bpp_consultant", groups=f"base.group_user,{BUSINESS_ADMIN},{PROJECT_ADMIN}"
        )
        cls.member = new_test_user(cls.env, login="bpp_member", groups="base.group_user,project.group_project_user")
        cls.contact = cls.env["res.partner"].create({"name": "Contact without user"})
        cls.customer = cls.env["res.partner"].create({"name": "Customer", "email": "customer@example.com"})
        cls.area = cls.env["business.area"].create({"name": "Sales"})
        cls.project = cls.env["business.project"].create(
            {
                "name": "Implementation",
                "customer_id": cls.customer.id,
                "company_id": cls.env.company.id,
                "date_start": "2026-01-10",
                "date_go_live": "2026-06-30",
            }
        )
        cls.process = cls._create_process(
            "P1",
            responsible_id=cls.member.partner_id.id,
            configuration_duration=3,
            testing_duration=2,
            step_ids=[
                Command.create({"name": "Second", "code": "S2", "sequence": 20, "responsible_id": cls.contact.id}),
                Command.create(
                    {
                        "name": "First",
                        "code": "S1",
                        "sequence": 10,
                        "description": "Open <orders>",
                        "responsible_id": cls.consultant.partner_id.id,
                    }
                ),
            ],
        )
        cls.simple = cls._create_process("P2")
        cls.abandoned = cls._create_process("P3", state="abandoned")

    @classmethod
    def _create_process(cls, code, **vals):
        return cls.env["business.process"].create(
            {"name": f"Process {code}", "code": code, "area_id": cls.area.id, "project_id": cls.project.id, **vals}
        )

    def _wizard(self, user=None):
        return (
            self.env["business.project.generate.tasks"]
            .with_user(user or self.consultant)
            .create({"project_id": self.project.id})
        )

    def _generate(self):
        self._wizard().action_generate()
        self.env.flush_all()
        self.env.invalidate_all()
        return self.project.odoo_project_id

    def _task(self, process):
        return process.odoo_task_ids.filtered(lambda t: not t.business_process_step_id)

    def test_project_values(self):
        """The generated project takes the name, customer, company and dates of the business project."""
        project = self._generate()
        self.assertRecordValues(
            project,
            [
                {
                    "name": "Implementation",
                    "partner_id": self.customer.id,
                    "company_id": self.env.company.id,
                    "user_id": self.consultant.id,
                }
            ],
        )
        self.assertEqual(str(project.date_start), "2026-01-10")
        self.assertEqual(str(project.date), "2026-06-30")

    def test_partial_dates(self):
        """A business project with only the go-live date can still be generated."""
        self.project.date_start = False
        self.assertTrue(self._generate())

    def test_structure(self):
        """Each process is a task and its steps are sub-tasks, in the order of the steps."""
        project = self._generate()
        task = self._task(self.process)
        self.assertEqual(task.project_id, project)
        self.assertEqual(task.name, "[P1] Process P1")
        self.assertFalse(task.parent_id)
        self.assertEqual(task.child_ids.sorted().mapped("name"), ["First", "Second"])
        self.assertEqual(task.child_ids.project_id, project)
        self.assertFalse(self._task(self.simple).child_ids)
        self.assertEqual(self.project.count_odoo_tasks, 4)

    def test_stages(self):
        """The generated project has stages of its own and the tasks start in the first one."""
        project = self._generate()
        self.assertEqual(project.type_ids.sorted("sequence").mapped("name"), ["To Do", "In Progress", "Done"])
        self.assertEqual(project.task_ids.stage_id.name, "To Do")

    def test_description_is_escaped(self):
        """The plain text description of a step is shown literally in the task."""
        self._generate()
        task = self.process.odoo_task_ids.filtered(lambda t: t.name == "First")
        self.assertIn("Open &lt;orders&gt;", task.description)

    def test_allocated_hours(self):
        """The task of the process carries its total duration."""
        self._generate()
        self.assertEqual(self._task(self.process).allocated_hours, 5)

    def test_assignees(self):
        """The user of the responsible is assigned; a step falls back to the process responsible."""
        self._generate()
        by_name = {task.name: task.user_ids for task in self.process.odoo_task_ids}
        self.assertEqual(by_name["First"], self.consultant)
        self.assertEqual(by_name["Second"], self.member)
        self.assertEqual(by_name["[P1] Process P1"], self.member)
        self.assertFalse(self._task(self.simple).user_ids)

    def test_assignee_not_internal_or_other_company(self):
        """Portal users and users without access to the company are not assigned."""
        portal = new_test_user(self.env, login="bpp_portal", groups="base.group_portal")
        company = self.env["res.company"].create({"name": "Other company"})
        foreign = new_test_user(
            self.env,
            login="bpp_foreign",
            groups="base.group_user",
            company_id=company.id,
            company_ids=[Command.set(company.ids)],
        )
        self.assertFalse(self.project._get_task_user(portal.partner_id))
        self.assertFalse(self.project._get_task_user(foreign.partner_id))

    def test_second_run_adds_only_missing(self):
        """A second run adds the new step and keeps the changes made on the existing tasks."""
        project = self._generate()
        task = self._task(self.process)
        task.name = "Renamed by the team"
        first = self.process.odoo_task_ids.filtered(lambda t: t.name == "First")
        first.active = False
        before = self.env["project.task"].with_context(active_test=False).search([("project_id", "=", project.id)])
        self.env["business.process.step"].create({"name": "Middle", "process_id": self.process.id, "sequence": 15})

        self.assertEqual(self._generate(), project)
        after = self.env["project.task"].with_context(active_test=False).search([("project_id", "=", project.id)])
        self.assertEqual((after - before).mapped("name"), ["Middle"])
        self.assertEqual((after - before).parent_id, task)
        self.assertEqual(task.name, "Renamed by the team")
        self.assertEqual(task.child_ids.sorted().mapped("name"), ["Middle", "Second"])

    def test_abandoned_not_proposed(self):
        """Abandoned processes are neither proposed nor generated."""
        wizard = self._wizard()
        self.assertEqual(wizard.process_ids, self.process | self.simple)
        wizard.process_ids = self.abandoned
        with self.assertRaises(UserError):
            wizard.action_generate()
        self.assertFalse(self.project.odoo_project_id)

    def test_selection_only(self):
        """Only the processes left in the wizard are generated."""
        action = self.project.with_user(self.consultant).action_generate_tasks()
        form = Form(self.env[action["res_model"]].with_user(self.consultant).with_context(**action["context"]))
        form.process_ids.remove(id=self.simple.id)
        form.save().action_generate()
        self.assertTrue(self.process.odoo_task_ids)
        self.assertFalse(self.simple.odoo_task_ids)

    def test_view_tasks(self):
        """The smart buttons open the tasks of the project and of the process."""
        project = self._generate()
        action = self.project.with_user(self.member).action_view_odoo_tasks()
        self.assertEqual(action["context"]["active_id"], project.id)
        action = self.process.action_view_odoo_tasks()
        self.assertEqual(self.env["project.task"].search_count(action["domain"]), 3)

    def test_rights(self):
        """Only a Business Admin who is also Project Administrator sees the button and can generate."""
        self.assertTrue(self.project.with_user(self.consultant).can_generate_tasks)
        only_business = new_test_user(self.env, login="bpp_business", groups=f"base.group_user,{BUSINESS_ADMIN}")
        self.assertFalse(self.project.with_user(only_business).can_generate_tasks)
        with self.assertRaises(UserError):
            self._wizard(only_business).action_generate()
        only_project = new_test_user(self.env, login="bpp_project", groups=f"base.group_user,{PROJECT_ADMIN}")
        with self.assertRaises(AccessError):
            self._wizard(only_project)

    def test_progress(self):
        """The process shows the share of closed step tasks and keeps its state."""
        self._generate()
        self.assertEqual(self.process.odoo_task_progress, 0)
        steps = self.process.odoo_task_ids.filtered("business_process_step_id")
        steps[0].state = "1_done"
        self.assertEqual(self.process.odoo_task_progress, 50)
        steps[1].state = "1_done"
        self.assertEqual(self.process.odoo_task_progress, 100)
        self.assertEqual(self.process.state, "draft")
        self._task(self.simple).state = "1_done"
        self.assertEqual(self.simple.odoo_task_progress, 100)

    def test_progress_archived_step(self):
        """A step left out by archiving its task does not keep the progress under 100%."""
        self._generate()
        steps = self.process.odoo_task_ids.filtered("business_process_step_id")
        steps[0].state = "1_done"
        self.assertEqual(self.process.odoo_task_progress, 50)
        steps[1].active = False
        self.assertEqual(self.process.odoo_task_progress, 100)

    def test_progress_without_project_rights(self):
        """A business user without access to Project still reads the progress."""
        self._generate()
        user = new_test_user(
            self.env, login="bpp_end", groups="base.group_user,deltatech_business_process.group_business_end_user"
        )
        self.assertEqual(self.process.with_user(user).odoo_task_progress, 0)
        self.assertEqual(self.process.with_user(user).count_odoo_tasks, 3)

    def test_no_notification(self):
        """The generation sends no assignment message and does not subscribe the customer."""
        self.project.project_manager_id = self.member.partner_id
        last = self.env["mail.message"].search([], order="id desc", limit=1)
        project = self._generate()
        self.assertEqual(project.user_id, self.member)
        self.assertEqual(project.privacy_visibility, "employees")
        followers = project.message_partner_ids | project.task_ids.message_partner_ids
        self.assertNotIn(self.customer, followers)
        notified = self.env["mail.message"].search(
            [("id", ">", last.id), ("model", "in", ("project.project", "project.task")), ("partner_ids", "!=", False)]
        )
        self.assertFalse(notified)

    def test_deleted_project(self):
        """After the Odoo project is deleted, a new one can be generated."""
        old = self._generate()
        old.unlink()
        self.env.invalidate_all()
        self.assertFalse(self.project.odoo_project_id)
        new = self._generate()
        self.assertTrue(new)
        self.assertEqual(self.project.count_odoo_tasks, 4)
