# © 2025 Deltatech / Terrabit
# Regression tests for reported issues

import csv
import io
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase

try:
    import git
except Exception:  # pragma: no cover
    git = None

REPO_PATH = "odoo.addons.deltatech_transport_change.models.transport_repo.TransportRepo"


@tagged("post_install", "-at_install")
class TestRelationalCsvHeaders(TransactionCase):
    """#3489: relational values are exported as XML IDs, so the header must use `field/id`."""

    def setUp(self):
        super().setUp()
        model = self.env["ir.model"]._get("res.partner")
        fields = self.env["ir.model.fields"].search(
            [("model_id", "=", model.id), ("name", "in", ("name", "country_id", "category_id"))]
        )
        self.category = self.env["res.partner.category"].create({"name": "Transport Tag Without XMLID"})
        self.partner = self.env["res.partner"].create(
            {
                "name": "Transport Partner",
                "country_id": self.env.ref("base.ro").id,
                "category_id": [(6, 0, self.category.ids)],
            }
        )
        self.cfg = self.env["transport.config"].create(
            {
                "name": "Partners",
                "model_id": model.id,
                "field_ids": [(6, 0, fields.ids)],
                "domain": f"[('id', '=', {self.partner.id})]",
            }
        )

    def _rows(self):
        csv_data, _filename = self.cfg._generate_csv_data()
        rows = list(csv.reader(io.StringIO(csv_data)))
        return rows[0], rows[1:]

    def test_relational_headers_use_id_subfield(self):
        header, rows = self._rows()
        self.assertIn("country_id/id", header)
        self.assertIn("category_id/id", header)
        self.assertIn("name", header)
        row = dict(zip(header, rows[0], strict=True))
        self.assertEqual(row["country_id/id"], "base.ro")
        # a related record without an external ID gets a stable one, not "model,id"
        self.assertEqual(self.env.ref(row["category_id/id"]), self.category)
        self.assertEqual(self.env.ref(row["id"]), self.partner)

    def test_csv_round_trip_resolves_relations_by_xmlid(self):
        # a record whose display name equals the XML ID must not be picked by the importer
        self.env["res.country"].create({"name": "base.ro", "code": "Q9"})
        header, rows = self._rows()
        result = self.env["res.partner"].load(header, rows)
        self.assertFalse([m for m in result["messages"] if m["type"] == "error"], result["messages"])
        self.assertEqual(result["ids"], [self.partner.id])
        self.assertEqual(self.partner.country_id, self.env.ref("base.ro"))
        self.assertEqual(self.partner.category_id, self.category)


@tagged("post_install", "-at_install")
@unittest.skipIf(git is None, "GitPython not installed; skip Git-related tests")
class TestRejectedPush(TransactionCase):
    """#3490: a rejected push must not be reported as a successful export."""

    def setUp(self):
        super().setUp()
        self.tmp = tempfile.mkdtemp(prefix="odoo_transport_push_test_")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.branch = "main"
        self.bare_dir = os.path.join(self.tmp, "remote.git")
        self.addCleanup(git.Repo.init(self.bare_dir, bare=True).close)

        # seed the remote branch from a first working copy
        self.other = git.Repo.init(os.path.join(self.tmp, "other"))
        self.addCleanup(self.other.close)
        self._config(self.other)
        self.other.git.checkout("-b", self.branch)
        self._commit_file(self.other, "README", "init\n")
        self.other.create_remote("origin", self.bare_dir)
        self.other.git.push("--set-upstream", "origin", self.branch)

        self.repo_rec = self.env["transport.repo"].create(
            {
                "name": "Local Repo",
                "module_name": "my_module",
                "repo_url": self.bare_dir,
                "repo_branch": self.branch,
                "credential_type": "https",
                "username": "user",
                "password": "token",
            }
        )
        patcher = patch(f"{REPO_PATH}._credentialized_url", autospec=True, side_effect=lambda self_, url: url)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _config(self, repo):
        self.addCleanup(repo.close)
        with repo.config_writer() as cw:
            cw.set_value("user", "name", "Test")
            cw.set_value("user", "email", "test@example.com")

    def _remote_files(self):
        bare = git.Repo(self.bare_dir)
        self.addCleanup(bare.close)
        return bare.git.ls_tree("-r", "--name-only", self.branch).split()

    def _commit_file(self, repo, name, content):
        with open(os.path.join(repo.working_tree_dir, name), "w", encoding="utf-8") as f:
            f.write(content)
        repo.git.add(A=True)
        repo.index.commit(f"update {name}")

    def _stale_clone(self):
        """Clone with a tracking branch, then advance the remote so the next push is rejected."""
        clone = git.Repo.clone_from(self.bare_dir, os.path.join(self.tmp, "clone"), branch=self.branch)
        self._config(clone)
        self._commit_file(self.other, "README", "remote advanced\n")
        self.other.git.push("origin", self.branch)
        with open(os.path.join(clone.working_tree_dir, "export.csv"), "w", encoding="utf-8") as f:
            f.write("id,name\n")
        return clone

    def test_rejected_tracked_push_raises(self):
        clone = self._stale_clone()
        self.assertIsNotNone(clone.head.reference.tracking_branch())
        # GitPython logs the rejected push as a WARNING; it is the expected outcome here
        with self.assertRaises(UserError), self.assertLogs("git.remote", "WARNING"):
            self.repo_rec._commit_and_push(clone, "Transport export")
        remote_files = self._remote_files()
        self.assertNotIn("export.csv", remote_files)

    def test_successful_tracked_push(self):
        clone = git.Repo.clone_from(self.bare_dir, os.path.join(self.tmp, "clone_ok"), branch=self.branch)
        self._config(clone)
        with open(os.path.join(clone.working_tree_dir, "export.csv"), "w", encoding="utf-8") as f:
            f.write("id,name\n")
        self.repo_rec._commit_and_push(clone, "Transport export")
        remote_files = self._remote_files()
        self.assertIn("export.csv", remote_files)

    def _remote_files(self):
        remote = git.Repo(self.bare_dir)
        try:
            return remote.git.ls_tree("-r", "--name-only", self.branch).split()
        finally:
            remote.close()

    def _config_for_export(self):
        model = self.env["ir.model"]._get("res.partner.category")
        name_field = self.env["ir.model.fields"]._get("res.partner.category", "name")
        self.env["res.partner.category"].create({"name": "Push Test Cat"})
        return self.env["transport.config"].create(
            {
                "name": "Push Test",
                "model_id": model.id,
                "field_ids": [(6, 0, name_field.ids)],
                "domain": "[]",
                "repo_id": self.repo_rec.id,
            }
        )

    def test_failed_push_keeps_last_export_and_warns(self):
        cfg = self._config_for_export()
        module_dir = os.path.join(self.tmp, "export_clone", "my_module")
        os.makedirs(module_dir)
        with open(os.path.join(module_dir, "__manifest__.py"), "w", encoding="utf-8") as f:
            f.write('{"name": "M", "version": "19.0.0.0.1", "data": []}\n')
        clone_repo = git.Repo.init(os.path.join(self.tmp, "export_clone"))
        self.addCleanup(clone_repo.close)
        with (
            patch(
                f"{REPO_PATH}._clone_to_temp",
                autospec=True,
                return_value=(clone_repo.working_tree_dir, clone_repo),
            ),
            patch(f"{REPO_PATH}._commit_and_push", autospec=True, side_effect=UserError("rejected")),
        ):
            action = cfg.action_export_csv()
        self.assertFalse(cfg.last_export)
        self.assertNotEqual(action["params"]["type"], "success")

    def test_failed_clone_keeps_last_export_and_warns(self):
        cfg = self._config_for_export()
        with patch(f"{REPO_PATH}._clone_to_temp", autospec=True, side_effect=UserError("clone failed")):
            action = cfg.action_export_csv()
        self.assertFalse(cfg.last_export)
        self.assertNotEqual(action["params"]["type"], "success")


@tagged("post_install", "-at_install")
@unittest.skipIf(git is None, "GitPython not installed; skip Git-related tests")
class TestExportIssue4568(TransactionCase):
    """#4568: file per configuration, notification from the list, no push without trace."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.model = cls.env["ir.model"]._get("res.partner.category")
        cls.name_field = cls.env["ir.model.fields"]._get("res.partner.category", "name")
        cls.category = cls.env["res.partner.category"].create({"name": "Issue 4568 Cat"})
        cls.repo_a = cls._repo("Repo A", "module_a")
        cls.repo_b = cls._repo("Repo B", "module_b")

    @classmethod
    def _repo(cls, name, module):
        return cls.env["transport.repo"].create(
            {
                "name": name,
                "module_name": module,
                "repo_url": f"https://example.com/org/{module}.git",
                "repo_branch": "main",
                "credential_type": "https",
                "username": "user",
                "password": "token",
            }
        )

    def _cfg(self, repo, name="Categories", domain=None):
        return self.env["transport.config"].create(
            {
                "name": name,
                "model_id": self.model.id,
                "field_ids": [(6, 0, self.name_field.ids)],
                "domain": domain or f"[('id', '=', {self.category.id})]",
                "repo_id": repo.id,
            }
        )

    def _clone_dir(self, module, with_manifest=True):
        root = tempfile.mkdtemp(prefix="odoo_transport_4568_")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        os.makedirs(os.path.join(root, module))
        if with_manifest:
            with open(os.path.join(root, module, "__manifest__.py"), "w", encoding="utf-8") as f:
                f.write('{"name": "M", "version": "19.0.0.0.1", "data": []}\n')
        repo_obj = git.Repo.init(root)
        self.addCleanup(repo_obj.close)
        return root, repo_obj

    def _export(self, configs, clones):
        """Run the export with a local clone per repository; return (action, pushed repositories)."""
        pushed = []

        def _clone(repo):
            return clones[repo.id]

        def _push(repo, repo_obj, message):
            pushed.append(repo)

        with (
            patch(f"{REPO_PATH}._clone_to_temp", autospec=True, side_effect=_clone),
            patch(f"{REPO_PATH}._commit_and_push", autospec=True, side_effect=_push),
            patch("shutil.rmtree"),
        ):
            action = configs.action_export_csv()
        return action, pushed

    def test_same_model_configs_write_distinct_files(self):
        cfg1 = self._cfg(self.repo_a, "First")
        cfg2 = self._cfg(self.repo_a, "Second")
        root, repo_obj = self._clone_dir("module_a")
        action, pushed = self._export(cfg1 | cfg2, {self.repo_a.id: (root, repo_obj)})
        self.assertEqual(action["params"]["type"], "success")
        data_dir = os.path.join(root, "module_a", "data")
        self.assertEqual(
            sorted(os.listdir(data_dir)),
            sorted(["res.partner.category.csv", f"res.partner.category-{cfg2.id}.csv"]),
        )
        # the first configuration keeps the historical name; another repository is independent
        self.assertEqual(cfg1._export_filename(), "res.partner.category.csv")
        self.assertEqual(self._cfg(self.repo_b)._export_filename(), "res.partner.category.csv")

    def test_export_filename_is_kept_after_the_first_export(self):
        cfg1 = self._cfg(self.repo_a, "First")
        cfg2 = self._cfg(self.repo_a, "Second")
        self._export(cfg1 | cfg2, {self.repo_a.id: self._clone_dir("module_a")})
        self.assertEqual(cfg1.export_filename, "res.partner.category.csv")
        self.assertEqual(cfg2.export_filename, f"res.partner.category-{cfg2.id}.csv")
        # deleting the first configuration does not move the second one to `<model>.csv`
        cfg1.unlink()
        self.assertEqual(cfg2._export_filename(), f"res.partner.category-{cfg2.id}.csv")
        # a new configuration does not take the file of an exported one
        cfg3 = self._cfg(self.repo_a, "Third")
        cfg2.export_filename = "res.partner.category.csv"
        self.assertEqual(cfg3._export_filename(), f"res.partner.category-{cfg3.id}.csv")

    def test_export_filename_reset_on_another_repository(self):
        cfg = self._cfg(self.repo_a)
        self._export(cfg, {self.repo_a.id: self._clone_dir("module_a")})
        self.assertTrue(cfg.export_filename)
        cfg.repo_id = self.repo_b
        self.assertFalse(cfg.export_filename)

    def test_failed_push_does_not_store_the_filename(self):
        cfg = self._cfg(self.repo_a)
        root, repo_obj = self._clone_dir("module_a")
        with (
            patch(f"{REPO_PATH}._clone_to_temp", autospec=True, return_value=(root, repo_obj)),
            patch(f"{REPO_PATH}._commit_and_push", autospec=True, side_effect=UserError("rejected")),
            patch("shutil.rmtree"),
        ):
            cfg.action_export_csv()
        self.assertFalse(cfg.export_filename)

    def test_failing_repository_keeps_trace_of_pushed_one(self):
        cfg_a = self._cfg(self.repo_a)
        cfg_b = self._cfg(self.repo_b)
        clones = {
            self.repo_a.id: self._clone_dir("module_a"),
            self.repo_b.id: self._clone_dir("module_b", with_manifest=False),
        }
        action, pushed = self._export(cfg_a | cfg_b, clones)
        self.assertEqual(pushed, [self.repo_a])
        self.assertTrue(cfg_a.last_export)
        self.assertFalse(cfg_b.last_export)
        self.assertEqual(action["params"]["type"], "warning")
        self.assertIn("1 repository export(s) failed", action["params"]["message"])
        self.assertTrue(any("Commit &amp; push succeeded" in m.body for m in cfg_a.message_ids))
        self.assertTrue(any("Export failed on main" in m.body for m in cfg_b.message_ids))

    def test_invalid_configuration_stops_before_any_push(self):
        cfg_a = self._cfg(self.repo_a)
        cfg_b = self._cfg(self.repo_b, "Empty", domain="[('id', '=', 0)]")
        clones = {self.repo_a.id: self._clone_dir("module_a"), self.repo_b.id: self._clone_dir("module_b")}
        with self.assertRaisesRegex(UserError, "Empty"):
            self._export(cfg_a | cfg_b, clones)

    def test_export_closes_the_clone(self):
        cfg = self._cfg(self.repo_a)
        root, repo_obj = self._clone_dir("module_a")
        with patch.object(type(repo_obj), "close", autospec=True) as close:
            self._export(cfg, {self.repo_a.id: (root, repo_obj)})
        # Repo.__del__ also calls close() on the repositories of other tests collected meanwhile
        own_calls = [c for c in close.call_args_list if c.args[0] is repo_obj]
        self.assertEqual(len(own_calls), 1)

    def test_notification_reloads_the_view(self):
        cfg = self._cfg(self.repo_a)
        action, _pushed = self._export(cfg, {self.repo_a.id: self._clone_dir("module_a")})
        self.assertEqual(action["params"]["next"]["tag"], "soft_reload")

    def test_list_server_action_returns_the_notification(self):
        cfg = self._cfg(self.repo_a)
        server_action = self.env.ref("deltatech_transport_change.server_action_transport_config_export")
        with patch(
            "odoo.addons.deltatech_transport_change.models.transport_config.TransportConfig.action_export_csv",
            autospec=True,
            return_value={"type": "ir.actions.client", "tag": "display_notification"},
        ):
            action = server_action.with_context(active_model=cfg._name, active_ids=cfg.ids).run()
        self.assertEqual(action["tag"], "display_notification")


@tagged("post_install", "-at_install")
class TestConfigFormIssue4568(TransactionCase):
    """#4568: labels, default credential type and the name proposed from the model."""

    def test_model_fields_have_distinct_labels(self):
        labels = self.env["transport.config"].fields_get(["model_id", "model_name"], ["string"])
        self.assertNotEqual(labels["model_id"]["string"], labels["model_name"]["string"])

    def test_new_repository_defaults_to_https(self):
        self.assertEqual(self.env["transport.repo"].default_get(["credential_type"])["credential_type"], "https")

    def test_onchange_keeps_a_manual_name(self):
        category_model = self.env["ir.model"]._get("res.partner.category")
        country_model = self.env["ir.model"]._get("res.country")
        with Form(self.env["transport.config"]) as form:
            form.model_id = category_model
            self.assertEqual(form.name, category_model.name)
            # the proposed name follows the model
            form.model_id = country_model
            self.assertEqual(form.name, country_model.name)
            # a name typed by the user is kept
            form.name = "Countries for the shops"
            form.model_id = category_model
            self.assertEqual(form.name, "Countries for the shops")
