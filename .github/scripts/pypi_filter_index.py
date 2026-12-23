#!/usr/bin/env python3
"""Local package index for pip: PyPI without the Odoo addons.

The CI image takes its packages from the OCA wheelhouse, which hides the Odoo addons that are not
from OCA. When the wheelhouse does not answer, pip needs another index for the usual packages
(requests, ezdxf...). The Odoo addons must still come only from the wheelhouse.

This index answers 404 for every Odoo addon and redirects the other names to PyPI.

Usage: pypi_filter_index.py [port]; then PIP_EXTRA_INDEX_URL=http://127.0.0.1:<port>/simple
"""

import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

PYPI = "https://pypi.org/simple"
DEFAULT_PORT = 8765


def target(path):
    """:return: the PyPI page of the package asked by pip, or None when it must not be served"""
    match = re.fullmatch(r"/simple/([A-Za-z0-9._-]+)/?", unquote(path.split("?")[0]))
    if not match:
        return None
    name = re.sub(r"[-_.]+", "-", match[1]).lower()
    # odoo-addon-x, and the older odoo14-addon-x
    if re.match(r"odoo\d*-addons?(-|$)", name):
        return None
    return f"{PYPI}/{name}/"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = target(self.path)
        if url:
            self.send_response(302)
            self.send_header("Location", url)
        else:
            self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_HEAD = do_GET

    def log_message(self, *args):
        """No access log: it would mix with the output of the job."""


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
