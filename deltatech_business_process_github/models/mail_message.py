# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import re
from urllib.parse import quote

from odoo import fields, models
from odoo.tools import html2plaintext

from .business_project import build_body
from .github_client import GithubError, GithubPending


class MailMessage(models.Model):
    _inherit = "mail.message"

    github_comment_id = fields.Integer(copy=False, readonly=True, index="btree_not_null")

    def _github_send_comment_create(self, client, outbox):
        """Send a chatter message as a GitHub comment (CA11), with its files (CA12)."""
        self.ensure_one()
        if self.github_comment_id:
            return
        issue = self.env[self.model].browse(self.res_id)
        if not issue.github_number:
            # the issue itself is still in the outbox: retried by the next sync
            raise GithubPending("The issue is not in GitHub yet")
        marker = f"<!-- bp-key: {outbox.request_key} -->"
        existing = client.find_comment_by_marker(issue.github_number, marker) if outbox.attempts else None
        if not existing:
            project = outbox.project_id
            lines = [html2plaintext(self.body or "").strip()]
            for attachment in self.attachment_ids:
                if not attachment.github_path:
                    # a name with "#", "?" or spaces would break the API path and the link
                    safe_name = re.sub(r"[^\w.-]+", "_", attachment.name or "file")
                    path = f"attachments/{issue.github_number}/{attachment.id}-{safe_name}"
                    branch = project.github_branch or "main"
                    message = f"Attachment of issue #{issue.github_number}"
                    try:
                        client.put_file(path, attachment.raw or b"", message, branch)
                    except GithubError as exc:
                        if exc.status != 422:
                            raise
                        # already uploaded by an attempt whose confirmation was lost
                        sha = client.get_file_sha(path, branch)
                        client.put_file(path, attachment.raw or b"", message, branch, sha=sha)
                    attachment.sudo().github_path = path
                label = re.sub(r"[\[\]]", "", attachment.name or "file")
                lines.append(f"- [{label}]({project._github_file_url(quote(attachment.github_path))})")
            author = self.author_id.name or self.email_from or ""
            footer = f"_Written by {author} in Odoo._"
            existing = client.create_comment(
                issue.github_number, build_body("\n".join(lines), footer, outbox.request_key)
            )
        self.sudo().github_comment_id = existing["id"]
