# ©  2019 Deltatech
# See README.rst file on addons root folder for license details

import base64
import logging
import zipfile
from io import BytesIO

from odoo import fields, models
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)


class ExportAttachment(models.TransientModel):
    _name = "export.attachment"
    _description = "Export attachment"

    name = fields.Char(string="File Name", readonly=True)
    data_file = fields.Binary(string="File", readonly=True)
    state = fields.Selection([("choose", "choose"), ("get", "get")], default="choose")
    domain = fields.Char(default='[("mimetype","not in",["application/pdf"])]')
    exported_count = fields.Integer(string="Exported attachments", readonly=True)
    skipped_url_count = fields.Integer(string="Skipped URL attachments", readonly=True)
    missing_info = fields.Text(string="Attachments without content", readonly=True)

    def _get_archive_member_name(self, attachment):
        """Filestore attachments keep their hashed path (unchanged behaviour);
        database-stored ones get a unique name under ``db/``."""
        if attachment.store_fname:
            return attachment.store_fname
        name = (attachment.name or "").replace("/", "_") or "attachment"
        return f"db/{attachment.id}_{name}"

    def do_export(self):
        buff = BytesIO()
        zip_archive = zipfile.ZipFile(buff, mode="w")

        domain = safe_eval(self.domain)
        attachments = self.env["ir.attachment"].search(domain)
        exported = 0
        skipped_url = 0
        missing = []
        for attachment in attachments:
            if attachment.type == "url":
                # URL attachments have no binary content to back up
                skipped_url += 1
                continue
            # ``raw`` reads the content from any storage backend
            # (filestore or database, ``db_datas``)
            content = attachment.raw
            if not content and attachment.file_size:
                # declared size but nothing readable (e.g. file lost from the filestore)
                missing.append(f"[{attachment.id}] {attachment.name}")
                continue
            zip_archive.writestr(self._get_archive_member_name(attachment), content or b"")
            exported += 1

        zip_archive.close()
        out = base64.encodebytes(buff.getvalue())
        buff.close()

        if missing:
            _logger.warning("Attachment export: %s attachments without content: %s", len(missing), missing)

        self.write(
            {
                "state": "get",
                "data_file": out,
                "name": "ExportOdooAttachment.zip",
                "exported_count": exported,
                "skipped_url_count": skipped_url,
                "missing_info": "\n".join(missing) or False,
            }
        )

        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Export attachment"),
            "res_model": "export.attachment",
            "view_mode": "form",
            "res_id": self.id,
            "views": [(False, "form")],
            "target": "new",
        }
