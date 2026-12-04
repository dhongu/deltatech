# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Export atașamente într-o arhivă ZIP" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL": în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md.
#
# Seedează un partener cu patru atașamente, câte unul pentru fiecare caz tratat la export:
# unul în filestore, unul stocat în baza de date, unul al cărui fișier a dispărut din
# filestore și un atașament de tip URL. Asistentul se deschide dintr-o acțiune de test, cu
# domeniul limitat la atașamentele partenerului.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_backup_attachment,deltatech_doc_screenshots \
#       --test-tags=/deltatech_backup_attachment:TestBackupAttachmentScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import base64
import os
import unittest
import zipfile
from io import BytesIO

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Ascunde bara de meniu de sub fundalul ferestrei: fundalul rămâne uniform, iar decuparea
# automată a capturii încadrează doar fereastra asistentului.
HIDE_NAVBAR = "() => document.querySelectorAll('.o_main_navbar').forEach((e) => (e.style.visibility = 'hidden'))"

ARCHIVE_LABELS = {
    "ro_RO": {
        "title": "Conținutul arhivei ExportOdooAttachment.zip",
        "member": "Fișier în arhivă",
        "size": "Dimensiune (octeți)",
    },
    "en_US": {
        "title": "Content of the ExportOdooAttachment.zip archive",
        "member": "File in the archive",
        "size": "Size (bytes)",
    },
}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestBackupAttachmentScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_backup_attachment"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        Attachment = env["ir.attachment"]
        ICP = env["ir.config_parameter"].sudo()

        cls.partner = env["res.partner"].create({"name": "Demo Client SRL", "is_company": True})
        link = {"res_model": "res.partner", "res_id": cls.partner.id}

        ICP.set_param("ir_attachment.location", "file")
        Attachment.create(dict(link, name="lista_preturi_2026.csv", raw=b"cod;denumire;pret\nCBL-325;Cablu;350\n"))
        lost = Attachment.create(
            dict(link, name="certificat_conformitate.txt", raw=b"Certificat de conformitate nr. 17/2026")
        )
        # fișierul a dispărut din filestore: dimensiunea rămâne în baza de date, conținutul nu
        os.remove(lost._full_path(lost.store_fname))

        ICP.set_param("ir_attachment.location", "db")
        Attachment.create(dict(link, name="fisa_client.txt", raw=b"Fisa client Demo Client SRL"))
        ICP.set_param("ir_attachment.location", "file")

        Attachment.create(dict(link, name="Catalog online", type="url", url="https://example.com/catalog"))

        # domeniul limitat la atașamentele partenerului, ca valoare implicită a asistentului:
        # capturile folosesc acțiunea reală a meniului
        domain = f'[("res_model", "=", "res.partner"), ("res_id", "=", {cls.partner.id})]'
        env["ir.default"].set("export.attachment", "domain", domain)
        cls.action = env.ref("deltatech_backup_attachment.action_export_attachment")
        env.flush_all()

    def _shots(self):
        return [
            {
                "url": f"action={self.action.id}",
                "name": "01_asistent_export_domeniu.png",
                "wait": ".modal div[name='domain']",
                "eval": HIDE_NAVBAR,
                "highlight": [".modal div[name='domain']", ".modal button[name='do_export']"],
            },
            {
                "url": f"action={self.action.id}",
                "name": "02_rezultat_export.png",
                "wait": ".modal button[name='do_export']",
                "click_btn": ".modal button[name='do_export']",
                "wait_after": ".modal .alert-warning",
                "eval": HIDE_NAVBAR,
                "highlight": [
                    ".modal p:has(div[name='exported_count'])",
                    ".modal .alert-warning",
                    ".modal div[name='data_file']",
                ],
            },
        ]

    def _archive_shot(self, lang):
        """Conținutul arhivei generate la pasul 2, ca tabel: numele fișierelor și dimensiunea."""
        wizard = self.env["export.attachment"].search([("state", "=", "get")], order="id desc", limit=1)
        self.assertTrue(wizard, "Exportul din browser nu a produs nicio arhivă.")
        archive = zipfile.ZipFile(BytesIO(base64.b64decode(wizard.data_file)))
        labels = ARCHIVE_LABELS[lang]
        rows = "".join(
            f"<tr><td>{info.filename}</td><td class='num'>{info.file_size}</td></tr>" for info in archive.infolist()
        )
        html = f"""<html><head><meta charset="utf-8"><style>
            body {{ font-family: Roboto, Arial, sans-serif; margin: 24px; color: #374151; }}
            h3 {{ margin: 0 0 12px; font-weight: 500; }}
            table {{ border-collapse: collapse; min-width: 640px; }}
            th, td {{ border: 1px solid #d8dadd; padding: 6px 12px; text-align: left; }}
            th {{ background: #f3f4f6; }}
            td.num {{ text-align: right; }}
        </style></head><body><h3>{labels["title"]}</h3>
        <table><tr><th>{labels["member"]}</th><th>{labels["size"]}</th></tr>{rows}</table></body></html>"""
        return [{"html": html, "name": "03_continut_arhiva.png"}]

    def _capture(self, lang):
        self.capture_screenshots(self._shots(), hide_systray=True, lang=lang)
        self.env.invalidate_all()
        self.capture_screenshots(self._archive_shot(lang), lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")
