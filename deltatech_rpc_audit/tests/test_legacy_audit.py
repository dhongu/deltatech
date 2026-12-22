# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Legacy ``/xmlrpc`` audit: the System Parameters must govern every service, and
the ORM call must be logged with all its arguments.

Before the fix, ``common`` and ``db`` calls were read with no database, so
``rpc_audit.enabled`` and ``rpc_audit.ignore_ips`` never applied to them; and the
``execute_kw`` keyword arguments and all but the first ``execute`` argument were
dropped from the line.
"""

import xmlrpc.client
from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests import tagged
from odoo.tests.common import HttpCase
from odoo.tools import config, mute_logger

from odoo.addons.deltatech_rpc_audit.controllers import rpc

AUDIT_LOGGER = "odoo.rpc.audit"


@tagged("post_install", "-at_install")
class TestLegacyAudit(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.rpc_user = cls.env["res.users"].create(
            {
                "name": "Legacy RPC Client",
                "login": "rpc-audit-legacy",
                "group_ids": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )
        cls.api_key = (
            cls.env["res.users.apikeys"].with_user(cls.rpc_user).sudo()._generate("rpc", "legacy audit test", False)
        )

    def setUp(self):
        super().setUp()
        # The settings are cached per database for a minute; every test sets its own.
        rpc._settings_cache.clear()
        self.addCleanup(rpc._settings_cache.clear)

    def _set_param(self, key, value):
        # Written through the ORM: ``set_param`` was renamed after 19.0.
        params = self.env["ir.config_parameter"].sudo()
        param = params.search([("key", "=", key)])
        if param:
            param.value = value
        else:
            params.create({"key": key, "value": value})

    @mute_logger("odoo.addons.rpc.controllers.xmlrpc")  # deprecation notice
    def _xmlrpc(self, service, method, params):
        response = self.url_open(
            f"/xmlrpc/2/{service}",
            data=xmlrpc.client.dumps(tuple(params), method),
            headers={"Content-Type": "text/xml"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response

    def _object(self, method, *params):
        return self._xmlrpc(
            "object", method, (self.env.cr.dbname, self.rpc_user.id, self.api_key, "res.partner", *params)
        )

    def _authenticate(self):
        return self._xmlrpc("common", "authenticate", (self.env.cr.dbname, self.rpc_user.login, self.api_key, {}))

    # ------------------------------------------------------------------ arguments

    def test_execute_kw_logs_keyword_arguments(self):
        with self.assertLogs(AUDIT_LOGGER, level="INFO") as logs:
            self._object("execute_kw", "search_read", [[]], {"fields": ["name"], "limit": 1})
        logged = "\n".join(logs.output)
        self.assertIn("method=search_read args=[[]]", logged)
        self.assertIn("kwargs={'fields': ['name'], 'limit': 1}", logged)

    def test_execute_logs_every_positional_argument(self):
        with self.assertLogs(AUDIT_LOGGER, level="INFO") as logs:
            self._object("execute", "search", [], 0, 1)
        logged = "\n".join(logs.output)
        self.assertIn("method=search args=[[], 0, 1] kwargs={}", logged)

    # ------------------------------------------------------- System Parameters

    def test_common_calls_are_logged_by_default(self):
        with self.assertLogs(AUDIT_LOGGER, level="INFO") as logs:
            self._authenticate()
            self._xmlrpc("common", "version", ())
        logged = "\n".join(logs.output)
        self.assertIn("service=common method=authenticate", logged)
        self.assertIn("service=common method=version", logged)
        self.assertNotIn(self.api_key, logged)

    def test_disabled_parameter_stops_common_calls(self):
        self._set_param(rpc._ENABLED_PARAM, "False")
        with self.assertNoLogs(AUDIT_LOGGER, level="INFO"):
            self._authenticate()
            self._xmlrpc("common", "version", ())
            self._object("execute_kw", "search_count", [[]])

    def test_ignored_ip_parameter_stops_common_calls(self):
        self._set_param(rpc._IGNORE_PARAM, "10.0.0.1, 127.0.0.1")
        with self.assertNoLogs(AUDIT_LOGGER, level="INFO"):
            self._authenticate()
            self._xmlrpc("common", "version", ())
            self._object("execute_kw", "search_count", [[]])

    def test_unknown_database_name_is_not_read(self):
        """A name the server does not serve falls back to the request's database.

        With no ``dbfilter`` configured any name used to pass, so random names sent
        to an unauthenticated ``common.authenticate`` each opened a registry and left
        a settings cache entry behind.
        """
        self._set_param(rpc._ENABLED_PARAM, "False")
        with mute_logger("odoo.http"):
            with self.assertNoLogs(AUDIT_LOGGER, level="INFO"):
                for name in ("no-such-db-1", "no-such-db-2"):
                    self._xmlrpc("common", "authenticate", (name, "x", "x", {}))
        self.assertFalse({"no-such-db-1", "no-such-db-2"} & set(rpc._settings_cache))

    def test_without_dbfilter_only_existing_databases_are_read(self):
        """With no ``dbfilter`` and no ``db_name``, ``db_filter`` lets any name through;
        the audit must still read only a database the server actually has."""
        dbname = self.env.cr.dbname
        no_filter = {"dbfilter": "", "db_name": []}
        with patch.dict(config._runtime_options, no_filter), patch.object(rpc, "request", SimpleNamespace(db=dbname)):
            self.assertEqual(rpc._rpc_db("common", "authenticate", ("no-such-db", "x", "x", {})), dbname)
            self.assertEqual(rpc._rpc_db("common", "authenticate", (dbname, "x", "x", {})), dbname)
            self.assertEqual(rpc._rpc_db("object", "execute_kw", ("no-such-db", 2, "x", "res.partner", "read")), dbname)
            self.assertTrue(rpc._is_served_db(dbname))
            self.assertFalse(rpc._is_served_db("no-such-db"))
