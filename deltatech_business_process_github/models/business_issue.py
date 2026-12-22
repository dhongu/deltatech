# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError

from .business_project import build_body
from .github_client import github_internal

LABEL_PREFIX = "bp:"
# fields whose change is sent to GitHub as title, labels or open/closed
ISSUE_PUSHED_FIELDS = {"name", "state", "severity", "category", "process_id", "step_test_id"}
# states only Terrabit sets on a Subscriber project (D3)
TERRABIT_STATES = {"allocated", "solved", "in_test"}


class BusinessIssue(models.Model):
    _inherit = "business.issue"

    github_number = fields.Integer(string="GitHub Issue", copy=False, readonly=True, index=True)
    github_url = fields.Char(string="GitHub Link", copy=False, readonly=True)
    github_role = fields.Selection(related="project_id.github_role")
    github_enabled = fields.Boolean(compute="_compute_github_enabled")
    github_sync_status = fields.Selection(
        string="GitHub Sync",
        selection=[("pending", "Pending sync"), ("synced", "In GitHub")],
        compute="_compute_github_enabled",
    )

    _github_number_unique = models.UniqueIndex("(project_id, github_number) WHERE github_number != 0")

    @api.depends("project_id.github_repo", "github_number", "state")
    def _compute_github_enabled(self):
        for issue in self:
            enabled = bool(issue.project_id and issue.project_id.sudo().github_repo)
            issue.github_enabled = enabled
            if not enabled or issue.state == "draft":
                issue.github_sync_status = False
            else:
                issue.github_sync_status = "synced" if issue.github_number else "pending"

    # ------------------------------------------------------------------ labels
    @api.model
    def _github_label_value(self, labels, kind):
        prefix = f"{LABEL_PREFIX}{kind}:"
        for label in labels:
            if label.startswith(prefix):
                return label[len(prefix) :]
        return False

    @api.model
    def _github_values_from_labels(self, labels, gh_state):
        """Odoo values carried by the ``bp:`` labels; GitHub wins for state and labels."""
        vals = {}
        selections = {name: dict(self._fields[name].selection) for name in ("state", "severity", "category")}
        for name, selection in selections.items():
            value = self._github_label_value(labels, name)
            if value in selection:
                vals[name] = value
        if gh_state == "closed" and "state" not in vals:
            vals["state"] = "closed"
        return vals

    def _github_labels(self):
        self.ensure_one()
        labels = [f"{LABEL_PREFIX}state:{self.state}"]
        if self.severity:
            labels.append(f"{LABEL_PREFIX}severity:{self.severity}")
        if self.category:
            labels.append(f"{LABEL_PREFIX}category:{self.category}")
        if self.process_id.code:
            labels.append(f"{LABEL_PREFIX}process:{self.process_id.code}")
        step = self.step_test_id.step_id
        if step:
            labels.append(f"{LABEL_PREFIX}step:{step.github_key or step.code}")
        return labels

    # ------------------------------------------------------------------ hooks
    def _github_check_terrabit_state(self):
        if github_internal(self.env):
            return
        if any(issue.project_id._github_is_subscriber() for issue in self):
            raise UserError(self.env._("On a project shared through GitHub, Terrabit sets this state."))

    def button_in_progress(self):
        self._github_check_terrabit_state()
        return super().button_in_progress()

    def button_solved(self):
        self._github_check_terrabit_state()
        return super().button_solved()

    def button_in_test(self):
        self._github_check_terrabit_state()
        return super().button_in_test()

    def button_send(self):
        res = super().button_send()
        self._github_enqueue("issue_create")
        return res

    def write(self, vals):
        res = super().write(vals)
        if not github_internal(self.env) and ISSUE_PUSHED_FIELDS & set(vals):
            self.filtered("github_number")._github_enqueue("issue_update")
        return res

    def _github_enqueue(self, operation):
        Outbox = self.env["business.github.outbox"]
        for issue in self:
            project = issue.project_id
            if not project or not project._github_is_configured() or issue.state == "draft":
                continue
            if operation == "issue_create" and issue.github_number:
                continue
            Outbox._enqueue(project, issue, operation)

    def _message_post_after_hook(self, message, msg_values):
        res = super()._message_post_after_hook(message, msg_values)
        if (
            not github_internal(self.env)
            and self.state != "draft"
            and self.project_id
            and self.project_id._github_is_configured()
            and message.message_type == "comment"
            and message.subtype_id == self.env.ref("mail.mt_comment")
        ):
            self.env["business.github.outbox"]._enqueue(self.project_id, message, "comment_create")
        return res

    # ------------------------------------------------------------------ outbox
    def _github_send_issue_create(self, client, outbox):
        """Create the GitHub issue once (CA8, CA9)."""
        self.ensure_one()
        if self.github_number:
            return
        marker = f"<!-- bp-key: {outbox.request_key} -->"
        existing = None
        if outbox.attempts:
            existing = client.find_issue_by_marker(marker, self.project_id._github_since_iso(outbox.create_date))
        if not existing:
            author = self.raise_by_id.name or self.create_uid.name
            footer = f"_Reported by {author} in Odoo, issue {self.code or self.id}._"
            labels = self._github_labels()
            client.ensure_labels(labels, client.list_labels())
            existing = client.create_issue(self.name, build_body(self.description, footer, outbox.request_key), labels)
        self.write({"github_number": existing["number"], "github_url": existing.get("html_url")})
        if self.state == "closed":
            client.update_issue(existing["number"], state="closed")

    def _github_send_issue_update(self, client, outbox):
        """Send title, labels and open/closed (CA13); non-``bp:`` labels are kept."""
        self.ensure_one()
        if not self.github_number:
            return
        current = client.request("GET", f"/issues/{self.github_number}")
        kept = [label["name"] for label in current.get("labels") or [] if not label["name"].startswith(LABEL_PREFIX)]
        labels = self._github_labels()
        client.ensure_labels(labels, client.list_labels())
        client.update_issue(
            self.github_number,
            title=self.name,
            labels=kept + labels,
            state="closed" if self.state == "closed" else "open",
        )
