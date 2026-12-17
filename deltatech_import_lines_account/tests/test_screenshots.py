# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Import note contabile, facturi și solduri inițiale" — generate în
# timpul testelor pe planul de conturi RO (`setup_country("ro")`, coduri de 6 cifre), în RO pentru
# fișă și în EN pentru readme/USAGE.md, plus GIF-ul demo (EN) pentru pagina de Apps.
#
# Asistentul se pregătește pe server (fișier încărcat, coloane recunoscute, previzualizare) și se
# deschide peste lista notelor contabile cu serviciul de acțiuni, ca dialogul pe care îl vede
# contabilul.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_import_lines_account,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import base64
import io
import json
import unittest

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

try:
    import openpyxl
except ImportError:
    openpyxl = None

WIZARD = "import.lines.account.wizard"


WIDE_DIALOG = (
    "const style = document.createElement('style');"
    "style.textContent = '.modal-dialog.modal-xl{max-width:1500px}';"
    "document.head.appendChild(style);"
)


def open_action_js(action, wide=False):
    """JS care deschide o acțiune (asistentul pregătit pe server sau lista importată)."""
    return (
        "(async () => {"
        + (WIDE_DIALOG if wide else "")
        + f"await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)});"
        "await new Promise((r) => setTimeout(r, 1500));"
        "document.activeElement && document.activeElement.blur();"
        "})()"
    )


def wizard_action(wizard, name):
    return {
        "type": "ir.actions.act_window",
        "res_model": WIZARD,
        "res_id": wizard.id,
        "views": [[False, "form"]],
        "target": "new",
        "name": name,
        "context": {"dialog_size": "extra-large"},
    }


@tagged("-at_install", "post_install", "fise_screenshots")
class TestImportLinesAccountScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_import_lines_account"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None or openpyxl is None:
            raise unittest.SkipTest("deltatech_doc_screenshots sau openpyxl indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Contabilitate SRL")
        env = cls.env
        company = env.company
        env.ref("base.user_admin").write({"company_ids": [(4, company.id)], "company_id": company.id})

        Account = env["account.account"].with_company(company)

        def account(code):
            return Account.search([("code", "=", code), *Account._check_company_domain(company)], limit=1)

        cls.acc = {code: account(code) for code in ("891000", "411100", "401100", "704000", "628000", "512100")}
        # 891 „Bilanț de deschidere" vine în planul RO ca „În afara bilanțului"; nu se poate combina
        # cu alte conturi într-o notă, deci se trece pe un tip de bilanț (vezi readme/CONFIGURE.md)
        cls.acc["891000"].account_type = "equity"

        cls.customer = env["res.partner"].create({"name": "Client Exemplu SRL", "ref": "CL-01", "is_company": True})
        cls.vendor = env["res.partner"].create({"name": "Furnizor Exemplu SRL", "ref": "FZ-01", "is_company": True})
        cls.misc = env["account.journal"].search(
            [("type", "=", "general"), ("code", "=", "MISC"), ("company_id", "=", company.id)], limit=1
        )
        cls.bank = env["account.journal"].search([("type", "=", "bank"), ("company_id", "=", company.id)], limit=1)

        today = fields.Date.today()
        cls.doc_date = today.replace(day=1) - relativedelta(days=1)  # ultima zi a lunii trecute
        cls.locked_date = cls.doc_date - relativedelta(months=2)
        company.fiscalyear_lock_date = cls.doc_date - relativedelta(months=1, day=31)
        cls.opening_date = cls.doc_date.replace(day=1)
        env.flush_all()

    # ------------------------------------------------------------------
    # fișiere și asistenți
    # ------------------------------------------------------------------
    @staticmethod
    def _xlsx(rows):
        book = openpyxl.Workbook()
        for row in rows:
            book.active.append(row)
        buffer = io.BytesIO()
        book.save(buffer)
        return base64.b64encode(buffer.getvalue())

    def _entry_rows(self):
        d = self.doc_date.strftime("%d.%m.%Y")
        locked = self.locked_date.strftime("%d.%m.%Y")
        vat = "21% S"  # nume comun vânzare/achiziție: decide sensul liniei și contul de TVA
        return [
            ["Număr", "Data", "Jurnal", "Cont", "Partener", "Explicație", "Debit", "Credit", "Taxe"],
            ["NC-101", d, "MISC", "628000", "FZ-01", "Grile: bază", 1000, None, vat],
            ["NC-101", d, "MISC", "442600", "FZ-01", "Grile: TVA", 210, None, vat],
            ["NC-101", d, "MISC", "401100", "FZ-01", "Grile: furnizor", None, 1210, None],
            ["NC-102", d, "MISC", "512100", None, "Comision bancar", None, 45, None],
            ["NC-102", d, "MISC", "627000", None, "Comision bancar", 45, None, None],
            ["NC-103", d, "MISC", "641000", None, "Salarii", 10000, None, None],
            ["NC-103", d, "MISC", "421000", None, "Salarii", None, 9900, None],
            ["NC-104", d, "MISC", "4119", "CL-01", "Încasare", None, 500, None],
            ["NC-104", d, "MISC", "512100", "CL-01", "Încasare", 500, None, None],
            ["NC-105", locked, "MISC", "612000", "FZ-01", "Chirie", 800, None, None],
            ["NC-105", locked, "MISC", "401100", "FZ-01", "Chirie", None, 800, None],
        ]

    def _invoice_rows(self):
        d = self.doc_date.strftime("%d.%m.%Y")
        due = (self.doc_date + relativedelta(days=30)).strftime("%d.%m.%Y")
        return [
            ["Număr", "Tip document", "Data facturii", "Scadență", "Partener", "Explicație", "Cont"]
            + ["Cantitate", "Preț unitar", "Taxe", "Sumă plătită", "Data plății", "Jurnal plată"],
            ["F-1001", "Factură client", d, due, "CL-01", "Servicii consultanță", "704000", 10, 150, "21% S"]
            + [1000, d, "BNK1"],
            ["F-1001", "Factură client", d, due, "CL-01", "Deplasare", "704000", 1, 300, "21% S", None, None, None],
            ["FF-2210", "Factură furnizor", d, due, "FZ-01", "Consultanță", "628000", 1, 1000, "21% S"]
            + [None, None, None],
        ]

    def _opening_rows(self):
        due = self.opening_date.strftime("%d.%m.%Y")
        return [
            ["Cont", "Partener", "Explicație", "Sold final debitor", "Sold final creditor", "Scadență"],
            ["512100", None, "Bancă", 15000, None, None],
            ["411100", "CL-01", "Factura F-0950", 2380, None, due],
            ["401100", "FZ-01", "Factura 5521", None, 1190, due],
            ["101200", None, "Capital social", None, 10000, None],
        ]

    def _wizard(self, import_type, rows, file_name, lang, **vals):
        values = {
            "import_type": import_type,
            "file": self._xlsx(rows),
            "file_name": file_name,
            "journal_id": self.misc.id if import_type != "invoice" else False,
        }
        values.update(vals)
        return self.env[WIZARD].with_context(lang=lang).create(values)

    def _opening_vals(self):
        return {
            "date": self.opening_date,
            "ref": "Solduri inițiale",
            "counterpart_account_id": self.acc["891000"].id,
        }

    def _seed_wizards(self, lang):
        """Asistenții în fiecare pas, înainte de orice import, cu mesajele în limba capturii."""
        seed = {}
        seed["upload"] = self._wizard("entry", self._entry_rows(), "note_contabile.xlsx", lang)
        seed["map"] = self._wizard("entry", self._entry_rows(), "note_contabile.xlsx", lang)
        seed["map"].action_load()
        seed["preview"] = self._wizard("entry", self._entry_rows(), "note_contabile.xlsx", lang)
        seed["preview"].action_load()
        seed["preview"].action_preview()
        seed["opening_upload"] = self._wizard(
            "opening", self._opening_rows(), "balanta_deschidere.xlsx", lang, **self._opening_vals()
        )
        template = seed["upload"].action_download_template()
        attachment = self.env["ir.attachment"].browse(int(template["url"].split("/")[-1].split("?")[0]))
        seed["template"] = attachment.raw
        self.env.flush_all()
        return seed

    def _seed_imports(self, lang):
        """Documentele importate: notele, facturile și soldurile inițiale."""
        seed = {}
        importer = self._wizard("entry", self._entry_rows(), "note_contabile.xlsx", lang)
        importer.action_load()
        importer.action_preview()
        importer.skip_errors = True
        seed["imported_action"] = importer.action_import()
        moves = self.env["account.move"].search(seed["imported_action"]["domain"], order="id")
        seed["vat_entry"] = moves.filtered(lambda m: m.ref == "NC-101")

        invoices = self._wizard("invoice", self._invoice_rows(), "facturi.xlsx", lang)
        invoices.action_load()
        invoices.action_preview()
        action = invoices.action_import()
        seed["invoice"] = self.env["account.move"].search(action["domain"]).filtered(lambda m: m.ref == "F-1001")

        opening = self._wizard("opening", self._opening_rows(), "balanta_deschidere.xlsx", lang, **self._opening_vals())
        opening.action_load()
        opening.action_preview()
        action = opening.action_import()
        seed["opening"] = self.env["account.move"].search(action["domain"])
        self.env.flush_all()
        return seed

    # ------------------------------------------------------------------
    # capturi
    # ------------------------------------------------------------------
    def _entries_url(self):
        action = self.env.ref("account.action_move_journal_line")
        menu = self.env.ref("account.menu_finance_entries")
        return f"action={action.id}&menu_id={menu.id}&model=account.move&view_type=list"

    def _action_name(self, lang):
        action = self.env.ref("deltatech_import_lines_account.action_import_lines_account_wizard")
        return action.with_context(lang=lang).name

    def _dialog_shot(self, name, wizard, highlight, wide=False, **extra):
        shot = {
            "url": self._entries_url(),
            "name": name,
            "wait": ".o_list_view",
            "eval": open_action_js(wizard_action(wizard, self._action_name(wizard.env.lang)), wide=wide),
            "eval_wait": 2000,
            "settle": 1500,
            "highlight": highlight,
        }
        shot.update(extra)
        return shot

    def _dialog_shots(self, lang):
        """Capturile asistentului, făcute înainte de import: lista din fundal e încă goală."""
        seed = self._seed_wizards(lang)
        return [
            self._dialog_shot(
                "01_asistent_tipuri.png",
                seed["upload"],
                [
                    ".modal div[name='import_type']",
                    ".modal div[name='file']",
                    ".modal div[name='journal_id']",
                    ".modal button[name='action_load']",
                ],
            ),
            {
                # tabelul HTML arată toate coloanele (pagina tipărită de LibreOffice le taie)
                "html": self.xlsx_to_html(seed["template"], title="import_journal_entries_template.xlsx", lang=lang),
                "name": "02_sablon_descarcat.png",
                "full": True,
            },
            self._dialog_shot(
                "03_asistent_coloane.png",
                seed["map"],
                [".modal div[name='column_ids']", ".modal button[name='action_preview']"],
            ),
            self._dialog_shot(
                "04_previzualizare_erori.png",
                seed["preview"],
                [".modal .alert-warning", ".modal div[name='skip_errors']", ".modal button[name='action_import']"],
                wide=True,
            ),
            self._dialog_shot(
                "08_asistent_solduri_initiale.png",
                seed["opening_upload"],
                [
                    ".modal div[name='import_type']",
                    ".modal div[name='date']",
                    ".modal div[name='counterpart_account_id']",
                ],
            ),
        ]

    def _result_shots(self, lang):
        seed = self._seed_imports(lang)
        invoice_action = self.env.ref("account.action_move_out_invoice_type")
        # fără id/xml_id: clientul folosește acțiunea întoarsă, cu titlul „Documente importate"
        imported = {k: v for k, v in seed["imported_action"].items() if k not in ("id", "xml_id", "path")}
        return [
            {
                "url": self._entries_url(),
                "name": "05_documente_importate.png",
                "wait": ".o_list_view",
                "eval": open_action_js(imported),
                "eval_wait": 2500,
                "settle": 1500,
            },
            dict(
                self.account_move_shot(seed["vat_entry"], "06_nota_tva_grile.png"),
                click_tab={"ro_RO": "Elemente jurnal", "en_US": "Journal Items"}[lang],
                highlight=["div[name='line_ids'] .o_list_renderer"],
                settle=2500,
            ),
            {
                "url": f"action={invoice_action.id}&id={seed['invoice'].id}&model=account.move&view_type=form",
                "name": "07_factura_cu_plata.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "full": True,
                "highlight": ["div[name='tax_totals']", "div[name='invoice_payments_widget']"],
            },
            dict(
                self.account_move_shot(seed["opening"], "09_nota_solduri_initiale.png"),
                click_tab={"ro_RO": "Elemente jurnal", "en_US": "Journal Items"}[lang],
                highlight=["div[name='line_ids'] .o_list_renderer"],
                settle=2500,
            ),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._dialog_shots("ro_RO"))
        self.capture_screenshots(self._result_shots("ro_RO"))

    def test_capture_usage(self):
        self.capture_screenshots(self._dialog_shots("en_US"), lang="en_US")
        self.capture_screenshots(self._result_shots("en_US"), lang="en_US")

    # ------------------------------------------------------------------
    # GIF demo (pagina de Apps e în engleză)
    # ------------------------------------------------------------------
    def _gif_steps(self):
        wizard = self._wizard("entry", self._entry_rows(), "journal_entries.xlsx", "en_US")
        return [
            {"goto": self._entries_url(), "wait": ".o_list_view"},
            {
                "caption": "Journal entries arrive as a spreadsheet",
                "eval": open_action_js(wizard_action(wizard, self._action_name("en_US")), wide=True),
            },
            {"wait": ".modal button[name='action_load']", "hold": 1200},
            {"caption": "The columns are recognised from their titles"},
            {"click": ".modal button[name='action_load']", "wait_after": ".modal div[name='column_ids']"},
            {"hold": 1500},
            {"caption": "The preview shows every error by row and column"},
            {"click": ".modal button[name='action_preview']", "wait_after": ".modal div[name='row_ids']"},
            {"hold": 2500},
            {"caption": "Entries with errors are skipped as a whole"},
            {"click": ".modal div[name='skip_errors'] input", "hold": 800},
            {"caption": "The balanced entries are created and posted"},
            {"click": ".modal button[name='action_import']", "wait_after": ".o_list_view", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
