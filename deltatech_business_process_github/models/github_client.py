# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Minimal GitHub REST client used by the project synchronization.

Plain ``requests`` (an Odoo dependency): no third-party GitHub library. Every GET can be
conditional (ETag): a ``304 Not Modified`` answer does not count against the rate limit,
so a sync on an unchanged repository costs nothing (CA14).
"""

import base64
import hashlib
import logging
import time

import requests

_logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"
TIMEOUT = 30
NOT_MODIFIED = object()


def github_internal(env):
    """True only for the module's own writes during a sync.

    The ``github_sync`` context key alone is not enough: an RPC client can send any context.
    The sync always runs as superuser (``sudo()``), which a client cannot get.
    """
    return env.su and bool(env.context.get("github_sync"))


class GithubError(Exception):
    """Readable error raised by the client; ``status`` is the HTTP status (0 = network)."""

    def __init__(self, message, status=0):
        super().__init__(message)
        self.status = status


class GithubPending(GithubError):
    """The write waits for another write (an issue not yet created): retried, not counted."""


class GithubRateLimit(GithubError):
    """The rate limit is exhausted; ``reset`` is the epoch second when it is restored."""

    def __init__(self, message, reset=0):
        super().__init__(message, status=403)
        self.reset = reset


def git_blob_sha(content):
    """The sha git gives to a blob: lets us skip a write when the file is unchanged."""
    header = f"blob {len(content)}\0".encode()
    return hashlib.sha1(header + content).hexdigest()  # noqa: S324 — git object id, not security


class GithubClient:
    def __init__(self, repo, token, etags=None, session=None):
        self.repo = (repo or "").strip().strip("/")
        self.token = (token or "").strip()
        # request url -> ETag; kept on the project between syncs
        self.etags = etags if etags is not None else {}
        self.session = session or requests.Session()

    # ------------------------------------------------------------------ transport
    def _headers(self, etag=None):
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "odoo-deltatech-business-process-github",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if etag:
            headers["If-None-Match"] = etag
        return headers

    def _url(self, path):
        if path.startswith("http"):
            return path
        return f"{GITHUB_API}/repos/{self.repo}{path}"

    def request(self, method, path, params=None, json=None, conditional=False):
        """Send a request; with ``conditional`` return ``NOT_MODIFIED`` on HTTP 304."""
        url = self._url(path)
        # one ETag per list, not per ``since`` value: the old values would pile up forever
        key_params = {k: v for k, v in (params or {}).items() if k != "since"}
        cache_key = url + ("?" + "&".join(f"{k}={v}" for k, v in sorted(key_params.items())) if key_params else "")
        etag = None
        if conditional and cache_key in self.etags:
            etag = self.etags[cache_key]
        try:
            response = self.session.request(
                method, url, params=params, json=json, headers=self._headers(etag), timeout=TIMEOUT
            )
        except requests.RequestException as exc:
            raise GithubError(f"GitHub is unreachable: {exc}") from exc

        if response.status_code == 304:
            return NOT_MODIFIED
        remaining = response.headers.get("X-RateLimit-Remaining")
        if response.status_code in (403, 429) and remaining == "0":
            reset = int(response.headers.get("X-RateLimit-Reset") or 0)
            raise GithubRateLimit("GitHub rate limit reached", reset=reset)
        if response.status_code >= 400:
            message = ""
            try:
                message = (response.json() or {}).get("message") or ""
            except ValueError:
                message = response.text[:200]
            raise GithubError(f"GitHub {response.status_code}: {message}", status=response.status_code)
        if conditional and response.headers.get("ETag"):
            self.etags[cache_key] = response.headers["ETag"]
        if response.status_code == 204 or not response.content:
            return {}
        return response.json()

    def get_all(self, path, params=None, conditional=False):
        """GET a paginated list (100 per page). Conditional only on the first page."""
        params = dict(params or {}, per_page=100, page=1)
        first = self.request("GET", path, params=params, conditional=conditional)
        if first is NOT_MODIFIED:
            return NOT_MODIFIED
        items = list(first or [])
        while len(first or []) == 100:
            params["page"] += 1
            first = self.request("GET", path, params=params)
            items.extend(first or [])
        return items

    # ------------------------------------------------------------------ repository
    def get_repo(self):
        return self.request("GET", "")

    def get_tree(self, branch):
        """Recursive tree of the branch, or ``NOT_MODIFIED`` when nothing changed."""
        return self.request("GET", f"/git/trees/{branch}", params={"recursive": "1"}, conditional=True)

    def get_blob(self, sha):
        data = self.request("GET", f"/git/blobs/{sha}")
        return base64.b64decode(data.get("content") or "")

    def get_file_sha(self, path, branch):
        try:
            data = self.request("GET", f"/contents/{path}", params={"ref": branch})
        except GithubError as exc:
            if exc.status == 404:
                return None
            raise
        return data.get("sha")

    def put_file(self, path, content, message, branch, sha=None):
        """Create or update a file; ``sha`` is the current blob sha (required to update)."""
        payload = {
            "message": message,
            "content": base64.b64encode(content).decode(),
            "branch": branch,
        }
        if sha:
            payload["sha"] = sha
        data = self.request("PUT", f"/contents/{path}", json=payload)
        return (data.get("content") or {}).get("sha")

    # ------------------------------------------------------------------ issues
    def create_issue(self, title, body, labels):
        return self.request("POST", "/issues", json={"title": title, "body": body, "labels": labels})

    def update_issue(self, number, **values):
        return self.request("PATCH", f"/issues/{number}", json=values)

    def ensure_labels(self, names, existing):
        """Create the labels missing from ``existing`` (a set, updated in place)."""
        for name in names:
            if name in existing:
                continue
            try:
                self.request("POST", "/labels", json={"name": name, "color": "c5def5"})
            except GithubError as exc:
                if exc.status != 422:  # 422 = already exists
                    raise
            existing.add(name)

    def list_labels(self):
        return {label["name"] for label in self.get_all("/labels")}

    def find_issue_by_marker(self, marker, since):
        """Issue whose body carries ``marker`` (a retry after a lost confirmation)."""
        for issue in self.get_all("/issues", params={"state": "all", "since": since}):
            if marker in (issue.get("body") or ""):
                return issue
        return None

    def create_comment(self, number, body):
        return self.request("POST", f"/issues/{number}/comments", json={"body": body})

    def find_comment_by_marker(self, number, marker):
        for comment in self.get_all(f"/issues/{number}/comments"):
            if marker in (comment.get("body") or ""):
                return comment
        return None

    @staticmethod
    def wait_hint(reset):
        return max(0, int(reset - time.time()))
