# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""In-memory GitHub used by the tests in place of ``GithubClient.request``."""

import base64
import hashlib
import json
import re
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from ..models.github_client import (
    NOT_MODIFIED,
    GithubClient,
    GithubError,
    git_blob_sha,
)


class FakeGithub:
    def __init__(self, repo="terrabit/customer-impl", branch="main"):
        self.repo = repo
        self.branch = branch
        self.files = {}  # path -> bytes
        self.issues = {}  # number -> dict
        self.comments = {}  # id -> dict
        self.labels = set()
        self.calls = []  # (method, path, conditional, answered 304)
        self.down = False
        self.not_found = False  # repository missing or not visible to the token
        # from the present: the module asks GitHub only for what changed since a recent date
        self.started = datetime.now(timezone.utc)
        self.clock = 0

    # ------------------------------------------------------------------ helpers for tests
    def put_json(self, path, data):
        self.files[path] = json.dumps(data).encode()

    def _now(self):
        self.clock += 1
        return (self.started + timedelta(seconds=self.clock)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def add_issue(self, title, body="", labels=(), state="open", login="terrabit-dev"):
        number = len(self.issues) + 1
        self.issues[number] = {
            "number": number,
            "title": title,
            "body": body,
            "state": state,
            "labels": [{"name": name} for name in labels],
            "html_url": f"https://github.com/{self.repo}/issues/{number}",
            "user": {"login": login},
            "updated_at": self._now(),
        }
        self.labels |= set(labels)
        return self.issues[number]

    def edit_issue(self, number, **values):
        issue = self.issues[number]
        if "labels" in values:
            values["labels"] = [{"name": name} for name in values["labels"]]
            self.labels |= {label["name"] for label in values["labels"]}
        issue.update(values, updated_at=self._now())

    def add_comment(self, number, body, login="terrabit-dev"):
        comment_id = 1000 + len(self.comments)
        self.comments[comment_id] = {
            "id": comment_id,
            "body": body,
            "issue_url": f"https://api.github.com/repos/{self.repo}/issues/{number}",
            "user": {"login": login},
            "updated_at": self._now(),
        }
        return self.comments[comment_id]

    # ------------------------------------------------------------------ transport
    @contextmanager
    def patched(self):
        fake = self

        def request(client, method, path, params=None, json=None, conditional=False):  # noqa: A002
            return fake.request(client, method, path, params=params, payload=json, conditional=conditional)

        with patch.object(GithubClient, "request", request):
            yield self

    def request(self, client, method, path, params=None, payload=None, conditional=False):
        if self.down:
            raise GithubError("GitHub is unreachable: connection refused")
        if self.not_found:
            raise GithubError("GitHub 404: Not Found", status=404)
        params = dict(params or {})
        params.pop("per_page", None)
        params.pop("page", None)
        result = self._route(method, path, params, payload)
        answered_304 = False
        if conditional:
            key = path + "?" + "&".join(f"{k}={v}" for k, v in sorted(params.items()))
            etag = hashlib.sha1(json_dumps(result).encode()).hexdigest()  # noqa: S324
            if client.etags.get(key) == etag:
                answered_304 = True
                result = NOT_MODIFIED
            else:
                client.etags[key] = etag
        self.calls.append((method, path, conditional, answered_304))
        return result

    def _route(self, method, path, params, payload):  # noqa: C901
        if path == "":
            return {"full_name": self.repo, "default_branch": self.branch}
        if path.startswith("/git/trees/"):
            return {
                "tree": [{"path": p, "type": "blob", "sha": git_blob_sha(c)} for p, c in sorted(self.files.items())]
            }
        if path.startswith("/git/blobs/"):
            sha = path.rsplit("/", 1)[1]
            for content in self.files.values():
                if git_blob_sha(content) == sha:
                    return {"content": base64.b64encode(content).decode()}
            raise GithubError("GitHub 404: Not Found", status=404)
        if path.startswith("/contents/"):
            file_path = path[len("/contents/") :]
            if method == "GET":
                if file_path not in self.files:
                    raise GithubError("GitHub 404: Not Found", status=404)
                return {"sha": git_blob_sha(self.files[file_path])}
            current = self.files.get(file_path)
            if current is not None and payload.get("sha") != git_blob_sha(current):
                raise GithubError("GitHub 422: sha wasn't supplied", status=422)
            self.files[file_path] = base64.b64decode(payload["content"])
            return {"content": {"sha": git_blob_sha(self.files[file_path])}}
        if path == "/labels":
            if method == "GET":
                return [{"name": name} for name in sorted(self.labels)]
            if payload["name"] in self.labels:
                raise GithubError("GitHub 422: already_exists", status=422)
            self.labels.add(payload["name"])
            return {"name": payload["name"]}
        if path == "/issues":
            if method == "POST":
                missing = set(payload.get("labels") or []) - self.labels
                if missing:
                    raise GithubError(f"GitHub 422: unknown labels {missing}", status=422)
                return self.add_issue(payload["title"], payload.get("body", ""), payload.get("labels") or [])
            since = params.get("since") or ""
            return [
                dict(i) for i in sorted(self.issues.values(), key=lambda i: i["updated_at"]) if i["updated_at"] >= since
            ]
        if path == "/issues/comments":
            since = params.get("since") or ""
            return [
                dict(c)
                for c in sorted(self.comments.values(), key=lambda c: c["updated_at"])
                if c["updated_at"] >= since
            ]
        match = re.match(r"^/issues/(\d+)(/comments)?$", path)
        if match:
            number = int(match.group(1))
            if match.group(2):
                if method == "POST":
                    return self.add_comment(number, payload["body"], login="odoo-bot")
                return [dict(c) for c in self.comments.values() if c["issue_url"].endswith(f"/{number}")]
            if method == "PATCH":
                self.edit_issue(number, **payload)
            return dict(self.issues[number])
        raise AssertionError(f"Unexpected GitHub call {method} {path}")


def json_dumps(value):
    return json.dumps(value, sort_keys=True, default=str)
