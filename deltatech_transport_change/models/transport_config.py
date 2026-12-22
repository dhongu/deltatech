import contextlib
import csv
import io
import logging
import shutil

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

from .transport_utils import _bump_manifest_version_inplace

_logger = logging.getLogger(__name__)


class TransportConfig(models.Model):
    _name = "transport.config"
    _description = "Transport Configuration Export"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(required=True)
    model_id = fields.Many2one("ir.model", string="Model")
    model_name = fields.Char(related="model_id.model", string="Model Technical Name", readonly=True)
    field_ids = fields.Many2many(
        "ir.model.fields",
        string="Fields",
        domain="[('model_id', '=', model_id)]",
        help="The fields to export. Only fields from the selected model are available.",
    )

    domain = fields.Char(string="Domain", help="Expression list, e.g. [('company_id','=',1)]")
    last_export = fields.Datetime(string="Last Export")
    repo_id = fields.Many2one("transport.repo", string="Git Repository")
    export_filename = fields.Char(
        string="Export File",
        readonly=True,
        copy=False,
        help="CSV file written in the data folder of the module. It is kept after the first export, "
        "so the configuration always updates the same file.",
    )

    @api.onchange("model_id")
    def _onchange_model_id(self):
        # Clear selected fields when model changes
        self.field_ids = [(5, 0, 0)]
        # propose the model name only when the user has not typed a name of their own
        if not self.name or self.env["ir.model"].search_count([("name", "=", self.name)], limit=1):
            self.name = self.model_id.name if self.model_id else ""

    def write(self, vals):
        if ("repo_id" in vals or "model_id" in vals) and "export_filename" not in vals:
            # another repository or model: the file name is chosen again at the next export
            vals = dict(vals, export_filename=False)
        return super().write(vals)

    @api.constrains("field_ids", "model_id")
    def _check_fields_match_model(self):
        for rec in self:
            if rec.field_ids and any(f.model_id.id != rec.model_id.id for f in rec.field_ids):
                raise ValidationError("All selected fields must belong to the chosen model.")

    def action_export_csv(self):
        # Batch flow (also handles single-record): group by repo (url+branch) and process with a single clone per group
        if not self:
            return True
        self.env["transport.repo"]._check_transport_access()

        # Validate all have repo and module
        for cfg in self:
            if not cfg.repo_id or not cfg.repo_id.module_name:
                raise UserError("All selected configurations must have a Repository set with a module_name.")

        # Generate every CSV before the first push: an error on one configuration (empty
        # domain, no fields) must stop the export before any repository is changed
        exports = {}
        for cfg in self:
            try:
                exports[cfg] = cfg._generate_csv_data()
            except UserError as e:
                raise UserError(f"{cfg.display_name}: {e}") from e

        repos = self.mapped("repo_id")

        total_exports = 0
        exported = self.browse()
        failed_groups = 0
        for repo in repos:
            # Enforce HTTPS + token
            cfgs = self.filtered(lambda c, repo=repo: c.repo_id == repo)
            branch = repo.repo_branch

            # Clone once
            try:
                # one clone per group using the group's repo record
                tmp_root, repo_obj = repo._clone_to_temp()
            except Exception as e:
                for c in cfgs:
                    c.message_post(body=f"[Git] Repository clone failed: {e}")
                failed_groups += 1
                continue

            # Prepare tracking for written files in this group
            written_files = []
            manifest_path = None

            try:
                for cfg in cfgs:
                    csv_data, filename = exports[cfg]
                    # Attach per-config CSV
                    cfg._attach_csv_in_chatter(filename, csv_data)
                    # Write into clone under module_name/data via repo method
                    csv_abs, manifest_abs, changed, rel = cfg.repo_id._write_csv_and_update_manifest(
                        repo_root=tmp_root, filename=filename, data_content=csv_data
                    )
                    manifest_path = manifest_abs
                    written_files.append(rel)

                # Bump manifest version once
                if manifest_path:
                    _bump_manifest_version_inplace(manifest_path)
            except Exception as e:
                # nothing was pushed for this repository; keep the error on the configurations
                # instead of rolling back the trace of the repositories already pushed
                for cfg in cfgs:
                    cfg.message_post(body=f"[Git] Export failed on {branch}: {e}")
                failed_groups += 1
                self._cleanup_clone(tmp_root, repo_obj)
                continue

            try:
                # Commit and push once
                commit_msg = f"Transport export: {', '.join(written_files)}"
                try:
                    repo._commit_and_push(repo_obj, commit_msg)
                    # Post summary message
                    for cfg in cfgs:
                        cfg.message_post(body=f"[Git] Commit & push succeeded on {branch}: {', '.join(written_files)}")
                    exported |= cfgs
                    # keep the file name, so this configuration updates the same file next time
                    for cfg in cfgs.filtered(lambda c: not c.export_filename):
                        cfg.export_filename = exports[cfg][1]
                    total_exports += len(cfgs)
                except Exception as e:
                    for cfg in cfgs:
                        cfg.message_post(body=f"[Git] Push failed on {branch}: {e}")
                    failed_groups += 1
            finally:
                self._cleanup_clone(tmp_root, repo_obj)

        # only the configurations whose push was confirmed are marked as exported
        exported.write({"last_export": fields.Datetime.now()})

        message = f"Exported {total_exports} dataset(s)."
        if failed_groups:
            message += f" {failed_groups} repository export(s) failed; see the chatter of the configurations."
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Exports completed" if not failed_groups else "Exports failed",
                "message": message,
                "type": "success" if not failed_groups else "warning",
                "sticky": bool(failed_groups),
                # reload the form or the list so Last Export and the chatter are up to date
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    @api.model
    def _cleanup_clone(self, tmp_root, repo_obj):
        # GitPython keeps `git cat-file` child processes alive until the repository is closed
        with contextlib.suppress(Exception):
            repo_obj.close()
        shutil.rmtree(tmp_root, ignore_errors=True)

    def _export_filename(self):
        """File name of the CSV in the target module.

        The name used at the first export is stored and reused. Before that, the first
        configuration of a model on a repository gets ``<model>.csv`` and the others get
        ``<model>-<id>.csv``, so they do not overwrite each other. Odoo reads the model
        from the part of the name before the first ``-``.
        """
        self.ensure_one()
        if self.export_filename:
            return self.export_filename
        model = self.model_id.model
        base = f"{model}.csv"
        if self.repo_id and self.id:
            others = self.search(
                [("repo_id", "=", self.repo_id.id), ("model_id", "=", self.model_id.id), ("id", "!=", self.id)]
            )
            if others.filtered(lambda c: c.export_filename == base or (not c.export_filename and c.id < self.id)):
                return f"{model}-{self.id}.csv"
        return base

    def _generate_csv_data(self):
        self.ensure_one()
        model = self.env[self.model_id.model]
        domain = safe_eval(self.domain or "[]")
        records = model.search(domain)
        if not records:
            raise UserError("There are no records for the given domain.")
        field_names = [n for n in self.field_ids.mapped("name") if n != "id"]
        if not field_names:
            raise UserError("You have not specified fields to export.")
        # relational values are written as external IDs, so the importer needs the
        # `field/id` header; records without an external ID get a stable `__export__` one
        header = ["id"] + [f"{name}/id" if model._fields[name].relational else name for name in field_names]
        rows = records.with_context(import_compat=True)._export_rows([path.split("/") for path in header])
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(header)
        writer.writerows(rows)
        csv_data = buf.getvalue()
        filename = self._export_filename()
        return csv_data, filename

    def _attach_csv_in_chatter(self, filename, csv_data):
        att = self.env["ir.attachment"].create(
            {
                "name": filename,
                "res_model": self._name,
                "res_id": self.id,
                "type": "binary",
                "mimetype": "text/csv",
                "raw": csv_data.encode("utf-8"),
            }
        )
        self.message_post(body=f"CSV export generated for model {self.model_id.model}.", attachment_ids=[att.id])
