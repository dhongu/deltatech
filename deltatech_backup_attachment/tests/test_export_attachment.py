import base64
import zipfile
from io import BytesIO

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestExportAttachment(TransactionCase):
    def _export(self, attachments):
        wizard = self.env["export.attachment"].create({"domain": f"[('id', 'in', {attachments.ids})]"})
        wizard.do_export()
        archive = zipfile.ZipFile(BytesIO(base64.b64decode(wizard.data_file)))
        return wizard, archive

    def test_export_db_and_file_storage(self):
        Attachment = self.env["ir.attachment"]
        ICP = self.env["ir.config_parameter"].sudo()

        ICP.set_param("ir_attachment.location", "db")
        db_attachment = Attachment.create({"name": "in_db.txt", "raw": b"stored in database"})
        self.assertFalse(db_attachment.store_fname)

        ICP.set_param("ir_attachment.location", "file")
        file_attachment = Attachment.create({"name": "in_file.txt", "raw": b"stored in filestore"})
        self.assertTrue(file_attachment.store_fname)

        url_attachment = Attachment.create({"name": "link", "type": "url", "url": "https://example.com"})

        wizard, archive = self._export(db_attachment | file_attachment | url_attachment)
        contents = sorted(archive.read(name) for name in archive.namelist())

        self.assertEqual(contents, [b"stored in database", b"stored in filestore"])
        self.assertIn(file_attachment.store_fname, archive.namelist())
        self.assertEqual(wizard.exported_count, 2)
        self.assertEqual(wizard.skipped_url_count, 1)
        self.assertFalse(wizard.missing_info)
