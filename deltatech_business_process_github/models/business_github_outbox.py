# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import logging

from odoo import api, fields, models

from .github_client import GithubError, GithubPending, GithubRateLimit

_logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 10


class BusinessGithubOutbox(models.Model):
    """Pending writes to GitHub.

    Every write goes through here: it is tried at once and, when GitHub is unreachable,
    retried by the sync cron. The ``request_key`` is stable for one logical write
    (database + record + operation) and travels in a hidden marker of the issue or comment
    body, so a retry after a lost confirmation finds what was already created (CA9).
    """

    _name = "business.github.outbox"
    _description = "GitHub Outbox"
    _order = "id"
    _check_company_auto = True

    project_id = fields.Many2one("business.project", required=True, ondelete="cascade", index=True, check_company=True)
    company_id = fields.Many2one(related="project_id.company_id", store=True)
    res_model = fields.Char(required=True)
    res_id = fields.Integer(required=True)
    operation = fields.Selection(
        [
            ("issue_create", "Create issue"),
            ("issue_update", "Update issue"),
            ("comment_create", "Create comment"),
            ("test_write", "Write test file"),
        ],
        required=True,
    )
    request_key = fields.Char(required=True, index=True)
    state = fields.Selection(
        [("pending", "Pending"), ("done", "Done"), ("error", "Failed")],
        default="pending",
        required=True,
        index=True,
    )
    attempts = fields.Integer()
    last_error = fields.Char()

    @api.model
    def _request_key(self, record, operation):
        uuid = self.env["ir.config_parameter"].sudo().get_param("database.uuid") or ""
        return f"{uuid[:8]}:{record._name}:{record.id}:{operation}"

    @api.model
    def _enqueue(self, project, record, operation, send=True):
        """Queue one write; an identical pending write is reused, not duplicated."""
        key = self._request_key(record, operation)
        outbox = self.sudo().search(
            [("request_key", "=", key), ("state", "=", "pending")],
            limit=1,
        )
        if not outbox:
            outbox = self.sudo().create(
                {
                    "project_id": project.id,
                    "res_model": record._name,
                    "res_id": record.id,
                    "operation": operation,
                    "request_key": key,
                }
            )
        if send and not self.env.context.get("github_defer_send"):
            outbox._send()
        return outbox

    def _send(self):
        """Send the pending writes; stop at the first rate limit."""
        clients = {}
        for outbox in self.filtered(lambda o: o.state == "pending"):
            project = outbox.project_id
            record = self.env[outbox.res_model].sudo().browse(outbox.res_id).exists()
            if not record or not project._github_is_configured():
                outbox.state = "done" if not record else "pending"
                continue
            client = clients.get(project.id) or project._github_client()
            clients[project.id] = client
            try:
                getattr(record.with_context(github_sync=True), f"_github_send_{outbox.operation}")(client, outbox)
            except GithubRateLimit as exc:
                outbox.last_error = str(exc)
                break
            except GithubPending as exc:
                # waits for another write; not a failed attempt
                outbox.last_error = str(exc)[:500]
                continue
            except GithubError as exc:
                attempts = outbox.attempts + 1
                outbox.write(
                    {
                        "attempts": attempts,
                        "last_error": str(exc)[:500],
                        "state": "error" if attempts >= MAX_ATTEMPTS else "pending",
                    }
                )
                _logger.info("GitHub outbox %s: %s", outbox.request_key, exc)
                continue
            outbox.write({"state": "done", "last_error": False})
        for project_id, client in clients.items():
            self.env["business.project"].browse(project_id).sudo()._github_save_etags(client)

    def action_retry(self):
        self.write({"state": "pending", "attempts": 0})
        self._send()
