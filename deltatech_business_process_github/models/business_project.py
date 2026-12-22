# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import base64
import json
import logging
import re
from datetime import datetime, timedelta, timezone

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import plaintext2html

from .github_client import NOT_MODIFIED, GithubClient, GithubError, GithubRateLimit, git_blob_sha

_logger = logging.getLogger(__name__)

PROCESS_PATH = re.compile(r"^processes/([^/]+)/process\.json$")
TEST_PATH = re.compile(r"^tests/[^/]+\.json$")
# wrong data in a repository file: the file is skipped, the other files are imported
FILE_DATA_ERRORS = (ValueError, TypeError, AttributeError, KeyError)
CONNECTION_FIELDS = ("github_repo", "github_role")
# reference of the partners created as authors of GitHub messages
GITHUB_AUTHOR_REF = "github-author"
META_SEPARATOR = "<!-- bp-meta -->"
KEY_MARKER = re.compile(r"<!-- bp-key: ([^ ]+) -->")
AUTHOR_LINE = re.compile(r"^_(?:Reported by|Written by) (.+?) in Odoo", re.MULTILINE)


def split_body(body):
    """Split a GitHub body written by this module into (text, author name, request key)."""
    body = body or ""
    text, _sep, meta = body.partition(META_SEPARATOR)
    author = AUTHOR_LINE.search(meta)
    key = KEY_MARKER.search(meta)
    return text.strip(), author.group(1) if author else "", key.group(1) if key else ""


def build_body(text, footer, request_key):
    return f"{(text or '').strip()}\n\n{META_SEPARATOR}\n---\n{footer}\n<!-- bp-key: {request_key} -->"


class BusinessProject(models.Model):
    _inherit = "business.project"

    github_repo = fields.Char(
        string="GitHub Repository",
        help="Private repository shared with the customer, as owner/name.",
        copy=False,
    )
    github_role = fields.Selection(
        [("subscriber", "Subscriber (customer)"), ("publisher", "Publisher (Terrabit)")],
        string="GitHub Role",
        default="subscriber",
        help="Publisher: writes the processes and reads the customer tests. "
        "Subscriber: reads the processes and writes the UAT tests. Issues go both ways.",
    )
    github_token = fields.Char(
        string="GitHub Token",
        copy=False,
        groups="deltatech_business_process.group_business_process_manager",
        help="Fine-grained personal access token limited to the repository, with read and "
        "write access to Contents and Issues.",
    )
    github_branch = fields.Char(string="GitHub Branch", default="main", copy=False)
    github_sync_state = fields.Selection(
        string="GitHub Status",
        selection=[("not_connected", "Not connected"), ("ok", "Synchronized"), ("error", "Error")],
        default="not_connected",
        copy=False,
        readonly=True,
    )
    github_sync_error = fields.Text(string="GitHub Sync Error", copy=False, readonly=True)
    github_last_sync = fields.Datetime(string="Last Sync", copy=False, readonly=True)
    github_resume_at = fields.Datetime(string="Sync Resumes At", copy=False, readonly=True)
    github_etags = fields.Json(copy=False)
    github_issues_since = fields.Char(copy=False)
    github_comments_since = fields.Char(copy=False)
    github_outbox_count = fields.Integer(string="Pending GitHub Writes", compute="_compute_github_outbox_count")

    def _compute_github_outbox_count(self):
        data = (
            self.env["business.github.outbox"]
            .sudo()
            ._read_group([("project_id", "in", self.ids), ("state", "!=", "done")], ["project_id"], ["__count"])
        )
        counts = {project.id: count for project, count in data}
        for project in self:
            project.github_outbox_count = counts.get(project.id, 0)

    # ------------------------------------------------------------------ helpers
    def _github_is_configured(self):
        self.ensure_one()
        project = self.sudo()
        return bool(project.github_repo and project.github_token)

    def _github_is_subscriber(self):
        return bool(self) and self._github_is_configured() and self.github_role == "subscriber"

    def _github_client(self):
        self.ensure_one()
        project = self.sudo()
        return GithubClient(project.github_repo, project.github_token, etags=dict(project.github_etags or {}))

    def _github_save_etags(self, client):
        # entries keyed by a ``since`` value (written by earlier versions) are never read again
        etags = {key: value for key, value in client.etags.items() if "since=" not in key}
        if dict(self.github_etags or {}) != etags:
            self.sudo().github_etags = etags

    def _github_file_url(self, path):
        return f"https://github.com/{self.sudo().github_repo}/blob/{self.github_branch or 'main'}/{path}"

    def _github_check_manager(self):
        if self.env.su:
            return
        if not self.env.user.has_group("deltatech_business_process.group_business_process_manager"):
            raise UserError(self.env._("Only a Business Admin can change the GitHub connection."))

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get("github_repo") for vals in vals_list):
            self._github_check_manager()
        return super().create(vals_list)

    def write(self, vals):
        # the repository and the role decide where Odoo writes and what is read-only
        if any(field in vals for field in CONNECTION_FIELDS):
            self._github_check_manager()
        return super().write(vals)

    @api.model
    def _github_author_partner(self, name, cache=None):
        """Partner shown as author of a message coming from GitHub (name only, no e-mail)."""
        name = (name or "").strip()
        if not name:
            return self.env["res.partner"]
        if cache is not None and name in cache:
            return cache[name]
        # the name comes from free text in GitHub: never reuse a real partner with the same name
        Partner = self.env["res.partner"].sudo()
        partner = Partner.search([("name", "=", name), ("ref", "=", GITHUB_AUTHOR_REF)], limit=1)
        partner = partner or Partner.create({"name": name, "ref": GITHUB_AUTHOR_REF})
        if cache is not None:
            cache[name] = partner
        return partner

    # ------------------------------------------------------------------ actions
    def action_github_connect(self):
        self._github_check_manager()
        for project in self.sudo():
            if not project._github_is_configured():
                raise UserError(self.env._("Fill in the repository and the token first."))
            client = project._github_client()
            try:
                repo = client.get_repo()
            except GithubError as exc:
                # the connection failed: the project stays not connected, so nothing syncs (CA2)
                project.write(
                    {
                        "github_sync_state": "not_connected",
                        "github_sync_error": self.env._(
                            "No access to %(repo)s: %(error)s", repo=project.github_repo, error=exc
                        ),
                    }
                )
                continue
            project.write(
                {
                    "github_branch": repo.get("default_branch") or "main",
                    "github_sync_state": "ok",
                    "github_sync_error": False,
                    "github_etags": {},
                    "github_issues_since": False,
                    "github_comments_since": False,
                }
            )
        return True

    def action_github_sync(self):
        self.check_access("read")
        for project in self.sudo():
            if project._github_is_configured() and project.github_sync_state != "not_connected":
                project._github_sync()
        return True

    def action_github_view_outbox(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("GitHub Outbox"),
            "res_model": "business.github.outbox",
            "view_mode": "list,form",
            "domain": [("project_id", "=", self.id), ("state", "!=", "done")],
        }

    @api.model
    def _cron_github_sync(self):
        now = fields.Datetime.now()
        projects = self.sudo().search([("github_repo", "!=", False), ("github_sync_state", "!=", "not_connected")])
        for project in projects:
            if not project._github_is_configured():
                continue
            if project.github_resume_at and project.github_resume_at > now:
                continue
            # one project with bad data must not stop the sync of the others
            try:
                with self.env.cr.savepoint():
                    project.with_company(project.company_id or self.env.company)._github_sync()
            except Exception as exc:
                _logger.exception("GitHub sync failed for project %s", project.display_name)
                project.write(
                    {
                        "github_sync_state": "error",
                        "github_sync_error": self.env._("Sync failed: %(error)s", error=exc),
                    }
                )

    # ------------------------------------------------------------------ synchronization
    def _github_sync(self):
        """Pull what changed in the repository, then send the pending writes."""
        self.ensure_one()
        project = self.sudo().with_context(github_sync=True)
        client = project._github_client()
        errors = []
        try:
            tree = client.get_tree(project.github_branch or "main")
            if tree is not NOT_MODIFIED:
                blobs = {item["path"]: item["sha"] for item in tree.get("tree", []) if item.get("type") == "blob"}
                if project.github_role == "subscriber":
                    errors += project._github_import_processes(client, blobs)
                else:
                    errors += project._github_import_tests(client, blobs)
            project._github_import_issues(client)
            project._github_import_comments(client)
            project._github_save_etags(client)
            outbox = (
                self.env["business.github.outbox"]
                .sudo()
                .search([("project_id", "=", project.id), ("state", "=", "pending")])
            )
            outbox.with_context(github_sync=False)._send()
        except GithubRateLimit as exc:
            # the import stopped halfway: keep the old ETags, so the next sync reads everything again
            project.write(
                {
                    "github_sync_state": "error",
                    "github_sync_error": self.env._("GitHub rate limit reached; the sync resumes later."),
                    "github_resume_at": datetime.fromtimestamp(exc.reset, tz=timezone.utc).replace(tzinfo=None)
                    if exc.reset
                    else False,
                }
            )
            return False
        except GithubError as exc:
            project.write({"github_sync_state": "error", "github_sync_error": str(exc)})
            return False
        project.write(
            {
                "github_sync_state": "ok",
                "github_sync_error": "\n".join(errors) or False,
                "github_last_sync": fields.Datetime.now(),
                "github_resume_at": False,
            }
        )
        return True

    def _github_read_json(self, client, path, sha, errors):
        try:
            data = json.loads(client.get_blob(sha).decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as exc:
            errors.append(self.env._("Skipped %(path)s: %(error)s", path=path, error=exc))
            return None
        if isinstance(data, list):
            data = data[0] if data else {}
        if not isinstance(data, dict):
            errors.append(self.env._("Skipped %(path)s: not a JSON object", path=path))
            return None
        return data

    # ---------------------------------------------------- processes (subscriber)
    def _github_import_processes(self, client, blobs):
        errors = []
        Process = self.env["business.process"].with_context(active_test=False)
        for path, sha in sorted(blobs.items()):
            if not PROCESS_PATH.match(path):
                continue
            process = Process.search([("project_id", "=", self.id), ("github_path", "=", path)], limit=1)
            if process and process.github_sha == sha:
                continue
            data = self._github_read_json(client, path, sha, errors)
            if data is None:
                continue
            try:
                with self.env.cr.savepoint():
                    self._github_upsert_process(process, path, sha, data)
            except FILE_DATA_ERRORS as exc:
                errors.append(self.env._("Skipped %(path)s: %(error)s", path=path, error=exc))
        return errors

    def _github_upsert_process(self, process, path, sha, data):
        library = self.env["business.process.library"]
        Process = self.env["business.process"]
        code = data.get("code") or PROCESS_PATH.match(path).group(1)
        if not process:
            # a process imported earlier from the library keeps its local record
            process = Process.search(
                [("project_id", "=", self.id), ("code", "=", code), ("github_path", "=", False)], limit=1
            )
        vals = {
            "name": data.get("name") or code,
            "code": code,
            "description": data.get("description") or "",
            "area_id": library._get_or_create_area(data.get("area") or self.env._("General")).id,
            "process_group_id": library._get_or_create_process_group(data.get("process_group")).id,
            "github_path": path,
            "github_sha": sha,
        }
        if data.get("module_type"):
            vals["module_type"] = data["module_type"]
        if data.get("implementation_stage"):
            vals["implementation_stage_id"] = library._get_or_create_implementation_stage(
                data["implementation_stage"]
            ).id
        if process:
            process.write(vals)
        else:
            vals.update({"project_id": self.id, "state": "draft"})
            process = Process.create(vals)

        Step = self.env["business.process.step"].with_context(active_test=False)
        existing = {step.github_key: step for step in Step.search([("process_id", "=", process.id)]) if step.github_key}
        seen = Step
        for index, step_data in enumerate(data.get("steps") or []):
            if not isinstance(step_data, dict):
                raise ValueError(self.env._("step %(index)s is not a JSON object", index=index + 1))
            key = step_data.get("code") or f"{process.code}-{index + 1}"
            step_vals = {
                "name": step_data.get("name") or key,
                "code": key,
                "sequence": step_data.get("sequence") or (index + 1) * 10,
                "description": step_data.get("description") or "",
                "details": step_data.get("details") or "",
                "active": True,
            }
            step = existing.get(key)
            if step:
                step.write(step_vals)
            else:
                step_vals.update({"process_id": process.id, "github_key": key})
                step = Step.create(step_vals)
            seen |= step
        (Step.browse([s.id for s in existing.values()]) - seen).filtered("active").write({"active": False})
        return process

    # ---------------------------------------------------- tests (publisher)
    def _github_import_tests(self, client, blobs):
        errors = []
        Test = self.env["business.process.test"]
        for path, sha in sorted(blobs.items()):
            if not TEST_PATH.match(path):
                continue
            test = Test.search([("github_path", "=", path), ("process_id.project_id", "=", self.id)], limit=1)
            if test and test.github_sha == sha:
                continue
            data = self._github_read_json(client, path, sha, errors)
            if data is None:
                continue
            try:
                with self.env.cr.savepoint():
                    self._github_upsert_test(test, path, sha, data, errors)
            except FILE_DATA_ERRORS as exc:
                errors.append(self.env._("Skipped %(path)s: %(error)s", path=path, error=exc))
        return errors

    def _github_upsert_test(self, test, path, sha, data, errors):
        Test = self.env["business.process.test"]
        process = self.env["business.process"].search(
            [("project_id", "=", self.id), ("code", "=", data.get("process_code"))], limit=1
        )
        if not process:
            errors.append(
                self.env._("Skipped %(path)s: process %(code)s not found", path=path, code=data.get("process_code"))
            )
            return
        tester = self._github_author_partner(data.get("tester"))
        vals = {
            "name": data.get("name") or path,
            "process_id": process.id,
            "scope": data.get("scope") or "user_acceptance",
            "state": data.get("state") or "done",
            "tester_id": tester.id,
            "date_start": data.get("date_start") or False,
            "date_end": data.get("date_end") or False,
            "github_path": path,
            "github_sha": sha,
        }
        if test:
            test.write(vals)
        else:
            test = Test.create(vals)
        self._github_write_step_tests(test, process, data.get("steps") or [])

    def _github_write_step_tests(self, test, process, steps_data):
        StepTest = self.env["business.process.step.test"]
        for step_data in steps_data:
            step_code = step_data.get("step_code")
            step = process.step_ids.filtered(lambda s, code=step_code: s.code == code)[:1]
            if not step:
                continue
            vals = {
                "result": step_data.get("result") or "draft",
                "observation": step_data.get("observation") or False,
                "data_used": step_data.get("data_used") or False,
                "data_result": step_data.get("data_result") or False,
                "date_start": step_data.get("date_start") or False,
                "date_end": step_data.get("date_end") or False,
                "test_started": True,
            }
            step_test = test.test_step_ids.filtered(lambda s, step=step: s.step_id == step)[:1]
            if step_test:
                step_test.write(vals)
            else:
                vals.update({"process_test_id": test.id, "step_id": step.id, "process_id": process.id})
                StepTest.create(vals)

    # ---------------------------------------------------- issues (both roles)
    def _github_import_issues(self, client):
        params = {"state": "all", "sort": "updated", "direction": "asc"}
        if self.github_issues_since:
            params["since"] = self.github_issues_since
        issues = client.get_all("/issues", params=params, conditional=True)
        if issues is NOT_MODIFIED:
            return
        uuid8 = (self.env["ir.config_parameter"].sudo().get_param("database.uuid") or "")[:8]
        Issue = self.env["business.issue"]
        issues = [data for data in issues if not data.get("pull_request")]
        # one read for the whole page instead of one search per issue
        local = {
            issue.github_number: issue
            for issue in Issue.search(
                [("project_id", "=", self.id), ("github_number", "in", [data["number"] for data in issues])]
            )
        }
        codes = {
            Issue._github_label_value({label["name"] for label in data.get("labels") or []}, "process")
            for data in issues
        }
        processes = {
            process.code: process
            for process in self.env["business.process"].search(
                [("project_id", "=", self.id), ("code", "in", [code for code in codes if code])]
            )
        }
        # a local change still waiting in the outbox wins over the older state read from GitHub
        waiting = set(
            self.env["business.github.outbox"]
            .sudo()
            .search(
                [
                    ("project_id", "=", self.id),
                    ("res_model", "=", "business.issue"),
                    ("operation", "=", "issue_update"),
                    ("state", "=", "pending"),
                ]
            )
            .mapped("res_id")
        )
        authors = {}
        for data in issues:
            issue = local.get(data["number"], Issue)
            if issue.id in waiting:
                continue
            text, author, key = split_body(data.get("body"))
            if not issue and key.startswith(f"{uuid8}:"):
                # created by this database; its outbox entry links it on retry
                continue
            labels = {label["name"] for label in data.get("labels") or []}
            vals = Issue._github_values_from_labels(labels, data.get("state"))
            vals.update({"name": data.get("title") or "", "github_url": data.get("html_url")})
            if vals.get("state") == "closed" and not issue.closed_date:
                vals["closed_date"] = fields.Date.context_today(self)
            if issue:
                if text != (issue.description or "").strip():
                    vals["description"] = text
                issue.write(vals)
                continue
            process = processes.get(Issue._github_label_value(labels, "process"), self.env["business.process"])
            vals.update(
                {
                    "project_id": self.id,
                    "process_id": process.id,
                    "area_id": process.area_id.id,
                    "description": text,
                    "github_number": data["number"],
                    "raise_by_id": self._github_author_partner(
                        author or (data.get("user") or {}).get("login"), authors
                    ).id,
                }
            )
            vals.setdefault("state", "open")
            Issue.create(vals)
        if issues:
            self.github_issues_since = max(data.get("updated_at") or "" for data in issues)

    def _github_import_comments(self, client):
        params = {"sort": "updated", "direction": "asc"}
        if self.github_comments_since:
            params["since"] = self.github_comments_since
        comments = client.get_all("/issues/comments", params=params, conditional=True)
        if comments is NOT_MODIFIED:
            return
        uuid8 = (self.env["ir.config_parameter"].sudo().get_param("database.uuid") or "")[:8]
        Message = self.env["mail.message"].sudo()
        Issue = self.env["business.issue"]
        subtype = self.env.ref("mail.mt_comment")

        def issue_number(data):
            return int((data.get("issue_url") or "0").rstrip("/").rsplit("/", 1)[-1] or 0)

        # one read for the whole page instead of one search per comment
        known = set(
            Message.search([("github_comment_id", "in", [data["id"] for data in comments])]).mapped("github_comment_id")
        )
        local = {
            issue.github_number: issue
            for issue in Issue.search(
                [("project_id", "=", self.id), ("github_number", "in", [issue_number(data) for data in comments])]
            )
        }
        authors = {}
        for data in comments:
            if data["id"] in known:
                continue
            text, author, key = split_body(data.get("body"))
            if key.startswith(f"{uuid8}:"):
                continue  # written by this database, linked by its outbox entry
            issue = local.get(issue_number(data))
            if not issue:
                continue
            partner = self._github_author_partner(author or (data.get("user") or {}).get("login"), authors)
            Message.create(
                {
                    "model": issue._name,
                    "res_id": issue.id,
                    "body": plaintext2html(text),
                    "message_type": "comment",
                    "subtype_id": subtype.id,
                    "author_id": partner.id,
                    "github_comment_id": data["id"],
                }
            )
        if comments:
            self.github_comments_since = max(data.get("updated_at") or "" for data in comments)

    # ---------------------------------------------------- publish (publisher)
    def action_github_publish(self):
        """Write one ``processes/<code>/process.json`` per process (CA15)."""
        self._github_check_manager()
        self.ensure_one()
        project = self.sudo()
        if project.github_role != "publisher" or not project._github_is_configured():
            raise UserError(self.env._("Only a connected Publisher project can publish processes."))
        processes = project.env["business.process"].search([("project_id", "=", project.id)])
        if not processes:
            raise UserError(self.env._("The project has no processes to publish."))
        wizard = (
            project.env["business.process.export"]
            .with_context(active_model="business.process", active_ids=processes.ids)
            .create({"include_modules": True})
        )
        wizard.do_export()
        items = json.loads(base64.b64decode(wizard.data_file))["processes"]
        client = project._github_client()
        branch = project.github_branch or "main"
        try:
            tree = client.request("GET", f"/git/trees/{branch}", params={"recursive": "1"})
            current = {item["path"]: item["sha"] for item in tree.get("tree", [])}
            for process, item in zip(processes, items, strict=True):
                folder = re.sub(r"[^\w.-]+", "_", process.code or str(process.id))
                path = f"processes/{folder}/process.json"
                content = (json.dumps(item, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n").encode()
                sha = git_blob_sha(content)
                if current.get(path) != sha:
                    sha = client.put_file(
                        path, content, f"Publish process {process.code}", branch, sha=current.get(path)
                    )
                process.sudo().with_context(github_sync=True).write({"github_path": path, "github_sha": sha})
        except GithubError as exc:
            raise UserError(self.env._("GitHub refused the publication: %s", exc)) from exc
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": self.env._("%s process(es) published.", len(processes)),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }

    @api.model
    def _github_since_iso(self, date):
        return ((date or fields.Datetime.now()) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
