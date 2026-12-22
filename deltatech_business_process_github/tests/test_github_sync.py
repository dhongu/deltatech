# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import json
from datetime import datetime
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

from ..models.github_client import GithubRateLimit
from .fake_github import FakeGithub

PROCESS = {
    "code": "BP-SAL-01",
    "name": "Order to cash",
    "area": "Sales",
    "description": "<p>From quotation to payment</p>",
    "steps": [
        {"code": "ST-1", "name": "Create quotation", "sequence": 10},
        {"code": "ST-2", "name": "Confirm order", "sequence": 20},
    ],
}


@tagged("post_install", "-at_install")
class TestGithubSync(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.admin = new_test_user(
            cls.env,
            login="bp_admin",
            groups="base.group_user,deltatech_business_process.group_business_process_manager",
        )
        cls.tester = new_test_user(
            cls.env,
            login="bp_tester",
            name="Ana Tester",
            groups="base.group_user,deltatech_business_process.group_business_process_responsible",
        )
        cls.project = cls.env["business.project"].create({"name": "Customer implementation", "code": "IMPL"})
        cls.area = cls.env["business.area"].create({"name": "Sales"})

    def setUp(self):
        super().setUp()
        self.github = FakeGithub()
        self.github.put_json("processes/BP-SAL-01/process.json", PROCESS)
        self.enterContext(self.github.patched())

    def _connect(self, project=None, role="subscriber"):
        project = (project or self.project).with_user(self.admin)
        project.write({"github_repo": self.github.repo, "github_token": "github_pat_test", "github_role": role})
        project.action_github_connect()
        return project

    def _sync(self, project=None):
        (project or self.project).with_user(self.tester).action_github_sync()

    def _process(self):
        return self.env["business.process"].search([("project_id", "=", self.project.id), ("code", "=", "BP-SAL-01")])

    def _uat_test(self, process):
        test = self.env["business.process.test"].create(
            {"name": "UAT order to cash", "process_id": process.id, "scope": "user_acceptance"}
        )
        for step in process.step_ids:
            self.env["business.process.step.test"].create(
                {"process_test_id": test.id, "step_id": step.id, "process_id": process.id}
            )
        return test

    def _sent_issue(self, process=None, **vals):
        process = process or self._process()
        issue = (
            self.env["business.issue"]
            .with_user(self.tester)
            .create(
                dict(
                    {
                        "name": "Wrong price on order",
                        "description": "The price list is ignored",
                        "project_id": self.project.id,
                        "process_id": process.id,
                        "severity": "major",
                        "category": "defect",
                    },
                    **vals,
                )
            )
        )
        issue.button_send()
        return issue

    # ------------------------------------------------------------------ connection
    def test_ca01_not_connected(self):
        """CA1: a project without a repository is not connected and the cron skips it."""
        self.assertEqual(self.project.github_sync_state, "not_connected")
        self.env["business.project"]._cron_github_sync()
        self.assertFalse(self.github.calls)

    def test_ca02_wrong_access(self):
        """CA2: no access to the repository → readable error, nothing synchronized."""
        self.github.down = True
        self._connect()
        self.assertEqual(self.project.github_sync_state, "not_connected")
        self.assertIn(f"No access to {self.github.repo}", self.project.github_sync_error)
        # even with GitHub back, a project that is not connected is never synchronized
        self.github.down = False
        self._sync()
        self.env["business.project"]._cron_github_sync()
        self.assertFalse(self._process())

    def test_connect_only_admin(self):
        """Only a Business Admin can connect a project."""
        with self.assertRaises(UserError):
            self.project.with_user(self.tester).action_github_connect()

    # ------------------------------------------------------------------ processes
    def test_ca03_import_processes(self):
        """CA3: after Sync now, the processes and steps of the repository are in the project."""
        self.github.put_json("processes/BP-PUR-01/process.json", dict(PROCESS, code="BP-PUR-01", name="Procure to pay"))
        self._connect()
        self._sync()
        processes = self.env["business.process"].search([("project_id", "=", self.project.id)])
        self.assertEqual(sorted(processes.mapped("code")), ["BP-PUR-01", "BP-SAL-01"])
        process = self._process()
        self.assertEqual(process.name, "Order to cash")
        self.assertEqual(process.step_ids.mapped("code"), ["ST-1", "ST-2"])
        self.assertEqual(self.project.github_sync_state, "ok")

    def test_ca04_synced_process_readonly(self):
        """CA4: a synchronized process and its steps are read-only; a local process is not."""
        self._connect()
        self._sync()
        process = self._process()
        self.assertTrue(process.github_readonly)
        with self.assertRaises(UserError):
            process.with_user(self.admin).name = "Changed"
        with self.assertRaises(UserError):
            process.step_ids[0].with_user(self.admin).name = "Changed"
        local = self.env["business.process"].create(
            {"name": "Local process", "project_id": self.project.id, "area_id": self.area.id}
        )
        local.with_user(self.admin).name = "Local process renamed"
        self.assertEqual(local.name, "Local process renamed")

    def test_client_context_does_not_bypass_guards(self):
        """The github_sync context key sent by a client does not lift the read-only or the role checks."""
        self._connect()
        self._sync()
        process = self._process().with_user(self.admin).with_context(github_sync=True)
        with self.assertRaises(UserError):
            process.name = "Changed"
        with self.assertRaises(UserError):
            process.step_ids[0].name = "Changed"
        with self.assertRaises(UserError):
            self.project.with_user(self.tester).with_context(github_sync=True).github_role = "publisher"

    def test_ca05_step_added_and_removed(self):
        """CA5: a new step appears after the next sync; a removed step is archived."""
        self._connect()
        self._sync()
        changed = dict(PROCESS, steps=[PROCESS["steps"][0], {"code": "ST-3", "name": "Invoice", "sequence": 30}])
        self.github.put_json("processes/BP-SAL-01/process.json", changed)
        self._sync()
        process = self._process()
        self.assertEqual(process.step_ids.mapped("code"), ["ST-1", "ST-3"])
        archived = (
            self.env["business.process.step"]
            .with_context(active_test=False)
            .search([("process_id", "=", process.id), ("code", "=", "ST-2")])
        )
        self.assertTrue(archived)
        self.assertFalse(archived.active)

    def test_invalid_process_json(self):
        """A process.json that does not parse is skipped and reported; the others are imported."""
        self.github.files["processes/BROKEN/process.json"] = b"{not json"
        self._connect()
        self._sync()
        self.assertTrue(self._process())
        self.assertIn("processes/BROKEN/process.json", self.project.github_sync_error)

    def test_wrong_values_in_process_file(self):
        """A process file with a step that is not an object is skipped; the others are imported."""
        self.github.put_json("processes/BAD/process.json", {"code": "BAD", "name": "Bad", "steps": [None]})
        self._connect()
        self._sync()
        self.assertTrue(self._process())
        self.assertFalse(
            self.env["business.process"].search([("project_id", "=", self.project.id), ("code", "=", "BAD")])
        )
        self.assertEqual(self.project.github_sync_state, "ok")
        self.assertIn("processes/BAD/process.json", self.project.github_sync_error)

    def test_cron_isolates_projects(self):
        """An unexpected error in one project does not stop the sync of the other projects."""
        self._connect()
        other = self.env["business.project"].create({"name": "Other implementation", "code": "OTH"})
        self._connect(other)
        Project = type(self.env["business.project"])
        original = Project._github_import_issues
        broken = self.project

        def import_issues(project, client):
            if project == broken:
                raise RuntimeError("unexpected data")
            return original(project, client)

        logger = "odoo.addons.deltatech_business_process_github.models.business_project"
        with patch.object(Project, "_github_import_issues", import_issues), self.assertLogs(logger, "ERROR"):
            self.env["business.project"]._cron_github_sync()
        self.assertEqual(self.project.github_sync_state, "error")
        self.assertIn("unexpected data", self.project.github_sync_error)
        self.assertEqual(other.github_sync_state, "ok")
        self.assertTrue(other.github_last_sync)

    def test_connection_fields_admin_only(self):
        """Only a Business Admin changes the repository or the role of a project."""
        self._connect()
        project = self.project.with_user(self.tester)
        with self.assertRaises(UserError):
            project.github_role = "publisher"
        with self.assertRaises(UserError):
            project.github_repo = "someone/else"

    # ------------------------------------------------------------------ tests (UAT)
    def test_ca06_ca07_uat_test_file(self):
        """CA6, CA7: closing a UAT test writes one file; closing it again updates the same file."""
        self._connect()
        self._sync()
        process = self._process()
        test = self._uat_test(process)
        test.test_step_ids[0].write({"result": "failed", "observation": "Price list ignored"})
        test.with_user(self.tester).action_run()
        test.with_user(self.tester).action_done()
        test_files = [p for p in self.github.files if p.startswith("tests/")]
        self.assertEqual(len(test_files), 1)
        data = json.loads(self.github.files[test_files[0]])
        self.assertEqual(data["process_code"], "BP-SAL-01")
        self.assertEqual(data["tester"], "Ana Tester")
        self.assertEqual([s["step_code"] for s in data["steps"]], ["ST-1", "ST-2"])
        self.assertEqual(data["steps"][0]["result"], "failed")
        self.assertEqual(data["steps"][0]["observation"], "Price list ignored")

        test.with_user(self.tester).action_draft()
        test.test_step_ids[0].write({"result": "passed"})
        test.with_user(self.tester).action_done()
        test_files = [p for p in self.github.files if p.startswith("tests/")]
        self.assertEqual(len(test_files), 1)
        self.assertEqual(json.loads(self.github.files[test_files[0]])["steps"][0]["result"], "passed")

    def test_ca17_only_uat_written(self):
        """CA17: an Internal test closed on a Subscriber project is not written in the repository."""
        self._connect()
        self._sync()
        test = self._uat_test(self._process())
        test.scope = "internal"
        test.action_run()
        test.action_done()
        self.assertFalse([p for p in self.github.files if p.startswith("tests/")])

    # ------------------------------------------------------------------ issues
    def test_ca08_issue_created(self):
        """CA8: a sent issue appears in GitHub with title, author, labels; Odoo shows the number."""
        self._connect()
        self._sync()
        process = self._process()
        test = self._uat_test(process)
        issue = self._sent_issue(process, step_test_id=test.test_step_ids[1].id)
        self.assertEqual(issue.github_number, 1)
        self.assertEqual(issue.github_sync_status, "synced")
        gh_issue = self.github.issues[1]
        self.assertEqual(gh_issue["title"], "Wrong price on order")
        self.assertIn("The price list is ignored", gh_issue["body"])
        self.assertIn("Reported by Ana Tester in Odoo", gh_issue["body"])
        labels = {label["name"] for label in gh_issue["labels"]}
        self.assertEqual(
            labels,
            {"bp:state:open", "bp:severity:major", "bp:category:defect", "bp:process:BP-SAL-01", "bp:step:ST-2"},
        )
        self.assertEqual(issue.github_url, gh_issue["html_url"])

    def test_draft_issue_stays_local(self):
        """A draft issue is not sent to GitHub."""
        self._connect()
        self._sync()
        self.env["business.issue"].create({"name": "Draft", "project_id": self.project.id})
        self.assertFalse(self.github.issues)

    def test_ca09_issue_queued_when_github_down(self):
        """CA9: GitHub unreachable → issue pending in the outbox, created once by the next sync."""
        self._connect()
        self._sync()
        self.github.down = True
        issue = self._sent_issue()
        self.assertFalse(issue.github_number)
        self.assertEqual(issue.github_sync_status, "pending")
        outbox = self.env["business.github.outbox"].search([("project_id", "=", self.project.id)])
        self.assertEqual(outbox.state, "pending")
        self.assertEqual(outbox.attempts, 1)

        self.github.down = False
        self.env["business.project"]._cron_github_sync()
        self.assertEqual(issue.github_number, 1)
        self.assertEqual(outbox.state, "done")
        self.env["business.project"]._cron_github_sync()
        self.assertEqual(len(self.github.issues), 1)

    def test_comment_waits_for_its_issue(self):
        """A comment on an issue not yet in GitHub waits without using attempts, then goes out."""
        self._connect()
        self._sync()
        self.github.down = True
        issue = self._sent_issue()
        issue.with_user(self.tester).message_post(
            body="More details", message_type="comment", subtype_xmlid="mail.mt_comment"
        )
        comment = self.env["business.github.outbox"].search([("operation", "=", "comment_create")])
        self.github.down = False
        comment._send()  # the issue is still only in the outbox
        self.assertEqual(comment.state, "pending")
        self.assertEqual(comment.attempts, 0)
        self.env["business.project"]._cron_github_sync()
        self.assertEqual(issue.github_number, 1)
        self.assertEqual(comment.state, "done", comment.last_error)

    def test_draft_issue_comment_stays_local(self):
        """A message on a draft issue is not queued for GitHub."""
        self._connect()
        self._sync()
        issue = (
            self.env["business.issue"]
            .with_user(self.tester)
            .create({"name": "Draft issue", "project_id": self.project.id, "process_id": self._process().id})
        )
        issue.message_post(body="Draft note", message_type="comment", subtype_xmlid="mail.mt_comment")
        self.assertFalse(self.env["business.github.outbox"].search([("project_id", "=", self.project.id)]))

    def test_ca09_lost_confirmation(self):
        """CA9: the issue was created but the answer was lost → the retry links it, no duplicate."""
        self._connect()
        self._sync()
        self.github.down = True
        issue = self._sent_issue()
        outbox = self.env["business.github.outbox"].search([("project_id", "=", self.project.id)])
        # GitHub created it, but Odoo never got the answer
        self.github.down = False
        # same body as the module writes: text, meta separator, footer and key
        body = (
            f"text\n\n<!-- bp-meta -->\n---\n_Reported by Ana Tester in Odoo._\n<!-- bp-key: {outbox.request_key} -->"
        )
        self.github.add_issue("Wrong price on order", body, ["bp:state:open"])
        self.env["business.project"]._cron_github_sync()
        self.assertEqual(len(self.github.issues), 1)
        self.assertEqual(issue.github_number, 1)

    def test_ca10_state_and_comment_from_github(self):
        """CA10: label bp:state:solved and a comment in GitHub → issue Solved, comment in chatter."""
        self.consultant = self.env["res.partner"].create({"name": "Ion Consultant"})
        self._connect()
        self._sync()
        issue = self._sent_issue()
        self.github.edit_issue(1, labels=["bp:state:solved", "bp:severity:major", "priority-high"])
        self.github.add_comment(
            1, "Fixed in the price list rule.\n\n<!-- bp-meta -->\n---\n_Written by Ion Consultant in Odoo._"
        )
        self._sync()
        self.assertEqual(issue.state, "solved")
        message = issue.message_ids.filtered(lambda m: m.github_comment_id)
        self.assertEqual(len(message), 1)
        self.assertIn("Fixed in the price list rule.", message.body)
        self.assertEqual(message.author_id.name, "Ion Consultant")
        # the name comes from free text: an existing partner with that name is never reused
        self.assertNotEqual(message.author_id, self.consultant)
        # the state set by the sync is not sent back
        self.assertFalse(
            self.env["business.github.outbox"].search(
                [("project_id", "=", self.project.id), ("operation", "=", "issue_update")]
            )
        )

    def test_ca11_chatter_message_to_github(self):
        """CA11: a chatter message becomes a GitHub comment; an internal note does not."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        issue.with_user(self.tester).message_post(
            body="Still wrong after the update", message_type="comment", subtype_xmlid="mail.mt_comment"
        )
        issue.with_user(self.tester).message_post(
            body="Internal remark", message_type="comment", subtype_xmlid="mail.mt_note"
        )
        bodies = [c["body"] for c in self.github.comments.values()]
        self.assertEqual(len(bodies), 1)
        self.assertIn("Still wrong after the update", bodies[0])
        self.assertIn("Written by Ana Tester in Odoo", bodies[0])
        # our own comment is not imported back on the next sync
        self._sync()
        self.assertEqual(len(issue.message_ids.filtered("github_comment_id")), 1)

    def test_attachment_name_sanitized(self):
        """A file name with "#", "?" or spaces is stored under a safe path."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        attachment = self.env["ir.attachment"].create(
            {"name": "raport #1 a?b.pdf", "raw": b"PDF", "res_model": issue._name, "res_id": issue.id}
        )
        issue.with_user(self.tester).message_post(
            body="Report", message_type="comment", subtype_xmlid="mail.mt_comment", attachment_ids=[attachment.id]
        )
        path = f"attachments/1/{attachment.id}-raport_1_a_b.pdf"
        self.assertEqual(self.github.files[path], b"PDF")
        body = next(iter(self.github.comments.values()))["body"]
        self.assertIn(f"[raport #1 a?b.pdf](https://github.com/{self.github.repo}/blob/main/{path})", body)

    def test_ca12_attachment(self):
        """CA12: a file attached to a message is stored under attachments/ and linked."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        attachment = self.env["ir.attachment"].create(
            {"name": "screen.png", "raw": b"PNG", "res_model": issue._name, "res_id": issue.id}
        )
        issue.with_user(self.tester).message_post(
            body="See the screenshot",
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
            attachment_ids=[attachment.id],
        )
        path = f"attachments/1/{attachment.id}-screen.png"
        outbox = self.env["business.github.outbox"].search([("operation", "=", "comment_create")])
        self.assertEqual(outbox.state, "done", outbox.last_error)
        self.assertEqual(self.github.files[path], b"PNG")
        body = next(iter(self.github.comments.values()))["body"]
        self.assertIn(f"[screen.png](https://github.com/{self.github.repo}/blob/main/{path})", body)

    def test_ca13_close_issue(self):
        """CA13: closing the issue in Odoo closes the GitHub issue with bp:state:closed."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        self.github.edit_issue(1, labels=["bp:state:in_test", "keep-me"])
        self._sync()
        self.assertEqual(issue.state, "in_test")
        issue.closed_date = "2026-12-22"
        issue.with_user(self.tester).button_done()
        gh_issue = self.github.issues[1]
        self.assertEqual(gh_issue["state"], "closed")
        labels = {label["name"] for label in gh_issue["labels"]}
        self.assertIn("bp:state:closed", labels)
        self.assertIn("keep-me", labels)
        self.assertNotIn("bp:state:in_test", labels)

    def test_reopen_issue(self):
        """The customer reopens an issue in test: the GitHub issue opens again with bp:state:reopened."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        issue.sudo().with_context(github_sync=True).state = "in_test"
        issue.with_user(self.tester).button_reopened()
        self.assertEqual(issue.state, "reopened")
        github_issue = self.github.issues[1]
        self.assertEqual(github_issue["state"], "open")
        self.assertIn("bp:state:reopened", {label["name"] for label in github_issue["labels"]})

    def test_ca14_nothing_changed(self):
        """CA14: nothing changed → only conditional requests, answered 304, no record updated."""
        self._connect()
        self._sync()
        self._sync()
        process = self._process()
        write_date = process.write_date
        self.github.calls.clear()
        self._sync()
        self.assertTrue(self.github.calls)
        self.assertTrue(all(conditional and not_modified for _m, _p, conditional, not_modified in self.github.calls))
        self.assertEqual(process.write_date, write_date)

    def test_ca16_customer_cannot_set_terrabit_states(self):
        """CA16: on a Subscriber project the customer cannot set Allocated / Solved / In test."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        with self.assertRaises(UserError):
            issue.with_user(self.tester).button_in_progress()
        self.assertTrue(issue.github_enabled)
        self.assertEqual(issue.github_role, "subscriber")

    # ------------------------------------------------------------------ publisher
    def test_ca15_publish_processes(self):
        """CA15: a Publisher project writes one process.json per process, in the library format."""
        self.github.files.clear()
        project = self._connect(role="publisher")
        process = self.env["business.process"].create(
            {"name": "Order to cash", "code": "BP-SAL-01", "project_id": project.id, "area_id": self.area.id}
        )
        self.env["business.process.step"].create({"name": "Create quotation", "process_id": process.id})
        project.action_github_publish()
        data = json.loads(self.github.files["processes/BP-SAL-01/process.json"])
        self.assertEqual(data["code"], "BP-SAL-01")
        self.assertEqual(data["steps"][0]["name"], "Create quotation")
        self.assertEqual(process.github_path, "processes/BP-SAL-01/process.json")
        # publishing again without changes writes nothing
        self.github.calls.clear()
        project.action_github_publish()
        self.assertFalse([c for c in self.github.calls if c[0] == "PUT"])

    def test_ca15_publish_hidden_for_subscriber(self):
        """CA15: a Subscriber project cannot publish."""
        project = self._connect()
        with self.assertRaises(UserError):
            project.action_github_publish()

    def test_ca18_customer_test_on_publisher(self):
        """CA18: on a Publisher project, the customer test file becomes a read-only test."""
        project = self._connect(role="publisher")
        process = self.env["business.process"].create(
            {"name": "Order to cash", "code": "BP-SAL-01", "project_id": project.id, "area_id": self.area.id}
        )
        step = self.env["business.process.step"].create({"name": "Create quotation", "process_id": process.id})
        self.github.put_json(
            "tests/IMPL-abc-1.json",
            {
                "process_code": "BP-SAL-01",
                "name": "UAT order to cash",
                "scope": "user_acceptance",
                "state": "done",
                "tester": "Ana Tester",
                "steps": [{"step_code": step.code, "result": "failed", "observation": "Price list ignored"}],
            },
        )
        self._sync(project)
        test = self.env["business.process.test"].search([("github_path", "=", "tests/IMPL-abc-1.json")])
        self.assertEqual(test.process_id, process)
        self.assertEqual(test.tester_id.name, "Ana Tester")
        self.assertEqual(test.test_step_ids.result, "failed")
        self.assertTrue(test.github_readonly)
        with self.assertRaises(UserError):
            test.with_user(self.admin).name = "Changed"

    def test_wrong_values_in_test_file(self):
        """A customer test file with a wrong state or date is skipped; the other files are imported."""
        project = self._connect(role="publisher")
        self.env["business.process"].create(
            {"name": "Order to cash", "code": "BP-SAL-01", "project_id": project.id, "area_id": self.area.id}
        )
        self.github.put_json("tests/IMPL-abc-1.json", {"process_code": "BP-SAL-01", "name": "Good"})
        self.github.put_json("tests/IMPL-abc-2.json", {"process_code": "BP-SAL-01", "state": "foo"})
        self.github.put_json("tests/IMPL-abc-3.json", {"process_code": "BP-SAL-01", "date_start": "azi"})
        self._sync(project)
        tests = self.env["business.process.test"].search([("github_path", "like", "tests/IMPL-abc-")])
        self.assertEqual(tests.mapped("github_path"), ["tests/IMPL-abc-1.json"])
        self.assertEqual(project.github_sync_state, "ok")
        self.assertIn("tests/IMPL-abc-2.json", project.github_sync_error)
        self.assertIn("tests/IMPL-abc-3.json", project.github_sync_error)

    def test_issue_from_customer_on_publisher(self):
        """An issue opened by the customer appears in the Terrabit project with its process."""
        project = self._connect(role="publisher")
        process = self.env["business.process"].create(
            {"name": "Order to cash", "code": "BP-SAL-01", "project_id": project.id, "area_id": self.area.id}
        )
        self.github.add_issue(
            "Wrong price",
            "The price list is ignored\n\n<!-- bp-meta -->\n---\n_Reported by Ana Tester in Odoo, issue I1._\n"
            "<!-- bp-key: otherdb1:business.issue:7:issue_create -->",
            ["bp:state:open", "bp:severity:critical", "bp:process:BP-SAL-01"],
        )
        self._sync(project)
        issue = self.env["business.issue"].search([("project_id", "=", project.id), ("github_number", "=", 1)])
        self.assertEqual(issue.process_id, process)
        self.assertEqual(issue.severity, "critical")
        self.assertEqual(issue.description, "The price list is ignored")
        self.assertEqual(issue.raise_by_id.name, "Ana Tester")

    # ------------------------------------------------------------------ edge cases
    def test_rate_limit(self):
        """Rate limit → the sync stops and resumes after the reset time."""
        self._connect()
        original = self.github.request

        def limited(client, *args, **kwargs):
            raise GithubRateLimit("GitHub rate limit reached", reset=4102444800)

        self.github.request = limited
        self._sync()
        self.github.request = original
        self.assertEqual(self.project.github_sync_state, "error")
        # the reset time from GitHub is UTC, like the Odoo datetime fields
        self.assertEqual(self.project.github_resume_at, datetime(2100, 1, 1))
        self.github.calls.clear()
        self.env["business.project"]._cron_github_sync()
        self.assertFalse(self.github.calls)

    def test_rate_limit_keeps_etags(self):
        """A rate limit in the middle of an import keeps the old ETags, so the next sync imports everything."""
        self.github.down = False
        project = self.project.with_user(self.admin)
        project.write({"github_repo": self.github.repo, "github_token": "github_pat_test"})
        project.action_github_connect()
        original = self.github.request

        def limited(client, method, path, *args, **kwargs):
            if path.startswith("/git/blobs/"):
                raise GithubRateLimit("GitHub rate limit reached", reset=0)
            return original(client, method, path, *args, **kwargs)

        self.github.request = limited
        self._sync()
        self.github.request = original
        self.assertFalse(self._process())
        self._sync()
        self.assertTrue(self._process())

    def test_etags_one_entry_per_list(self):
        """The ETag of the issue and comment lists does not depend on ``since``: no entry piles up."""
        self._connect()
        self._sync()
        self._sent_issue()
        self.github.add_comment(1, "Answer\n\n<!-- bp-meta -->\n---\n_Written by Ion Consultant in Odoo._")
        self._sync()
        self._sync()
        keys = list(self.project.github_etags)
        self.assertFalse([key for key in keys if "since=" in key])
        self.assertEqual(len([key for key in keys if "/issues?" in key]), 1)

    def test_pending_local_change_not_overwritten(self):
        """A local change still in the outbox is not overwritten by the older state from GitHub."""
        self._connect()
        self._sync()
        issue = self._sent_issue()
        self.github.down = True
        issue.with_user(self.tester).severity = "critical"
        self.github.down = False
        self.github.edit_issue(1, title="Renamed in GitHub")
        self._sync()
        self.assertEqual(issue.severity, "critical")
        labels = {label["name"] for label in self.github.issues[1]["labels"]}
        self.assertIn("bp:severity:critical", labels)

    def test_token_hidden_from_users(self):
        """Only a Business Admin can read the token."""
        self._connect()
        with self.assertRaises(Exception):  # noqa: B017 — AccessError on a field restricted by groups
            self.project.with_user(self.tester).read(["github_token"])
        form = Form(self.project.with_user(self.tester))
        self.assertNotIn("github_token", form._view["fields"])
