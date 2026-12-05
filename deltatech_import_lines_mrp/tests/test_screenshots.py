# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Import componente în comenzi de producție" — în RO pentru fișă și
# în EN pentru readme/USAGE.md, plus GIF-ul demo (EN) pentru pagina de Apps.
#
# Asistentul se pregătește pe server (fișier încărcat, coloane mapate, previzualizare) și se
# deschide peste comanda de producție cu serviciul de acțiuni, ca dialogul pe care îl vede
# planificatorul.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_import_lines_mrp,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import base64
import io
import json
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

try:
    import openpyxl
except ImportError:
    openpyxl = None

WIZARD = "import.lines.wizard"


def open_wizard_js(wizard, name):
    """JS care deschide asistentul deja pregătit pe server, ca dialog peste comanda de producție."""
    action = {
        "type": "ir.actions.act_window",
        "res_model": WIZARD,
        "res_id": wizard.id,
        "views": [[False, "form"]],
        "target": "new",
        "name": name,
        "context": {"import_lines_model": wizard.res_model, "dialog_size": "extra-large"},
    }
    return (
        "(async () => {"
        f"await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)});"
        "await new Promise((r) => setTimeout(r, 1500));"
        "document.activeElement && document.activeElement.blur();"
        "})()"
    )


@tagged("-at_install", "post_install", "fise_screenshots")
class TestImportLinesMrpScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_import_lines_mrp"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None or openpyxl is None:
            raise unittest.SkipTest("deltatech_doc_screenshots sau openpyxl indisponibil")
        super().setUpClass()
        env = cls.env
        env["res.lang"]._activate_lang("en_US")
        cls.prepare_ro_company(name="Demo Mobilier SRL")
        company = env.company
        admin = env.ref("base.user_admin")
        groups = env.ref("mrp.group_mrp_manager") | env.ref("stock.group_stock_manager") | env.ref("uom.group_uom")
        admin.write(
            {
                "group_ids": [Command.link(group.id) for group in groups],
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
            }
        )
        # duzina vine arhivată; asistentul găsește doar unitățile de măsură active
        env.ref("uom.product_uom_dozen").active = True
        product = env["product.product"]
        cls.cabinet = product.create({"name": "Dulap arhivă", "default_code": "DA-03", "is_storable": True})
        cls.board = product.create({"name": "Placă PAL 18 mm", "default_code": "PAL-18", "is_storable": True})
        cls.edge = product.create({"name": "Cant ABS 2 mm", "default_code": "CANT-2", "is_storable": True})
        cls.hinge = product.create({"name": "Balama aplicată", "default_code": "BAL-01", "is_storable": True})
        cls.handle = product.create({"name": "Mâner aluminiu", "default_code": "MAN-01", "is_storable": True})
        cls.cutting = product.create({"name": "Serviciu debitare", "default_code": "SRV-DEB", "type": "service"})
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
        # în 20 un câmp Binary primește base64 doar ca str (bytes ridică TypeError)
        return base64.b64encode(buffer.getvalue()).decode()

    def _rows(self, lang):
        # unitatea de măsură se caută după numele ei în limba utilizatorului
        unit = self.env.ref("uom.product_uom_unit").with_context(lang=lang).name
        dozen = self.env.ref("uom.product_uom_dozen").with_context(lang=lang).name
        return [
            ["Cod", "Denumire", "Cantitate", "U.M."],
            ["PAL-18", "Placă PAL 18 mm", 24, unit],
            ["CANT-2", "Cant ABS 2 mm", "36,5", unit],
            ["BAL-01", "Balama aplicată", 2, dozen],
            ["DA-03", "Dulap arhivă", 1, unit],
            ["SRV-DEB", "Serviciu debitare", 4, unit],
        ]

    def _production(self, origin):
        return self.env["mrp.production"].create({"product_id": self.cabinet.id, "product_qty": 4, "origin": origin})

    def _wizard(self, production, rows, file_name, lang):
        ctx = {"active_model": "mrp.production", "active_id": production.id, "lang": lang}
        values = {"file": self._xlsx(rows), "file_name": file_name}
        return self.env[WIZARD].with_context(**ctx).create(values)

    def _prepared(self, production, lang, step):
        """Asistentul oprit la pasul ``step``: file, map sau preview."""
        wizard = self._wizard(production, self._rows(lang), "lista_debitare.xlsx", lang)
        if step in ("map", "preview"):
            wizard.action_load()
            # „Denumire" e recunoscută ca Descriere, țintă pe care comanda de producție nu o folosește
            wizard.column_ids.filtered(lambda c: c.column_index == 2).target = False
        if step == "preview":
            wizard.action_preview()
        return wizard

    @staticmethod
    def _form_url(record):
        return f"id={record.id}&model={record._name}&view_type=form"

    def _mo_url(self, production):
        action = self.env.ref("mrp.mrp_production_action")
        menu = self.env.ref("mrp.menu_mrp_production_action")
        return f"action={action.id}&menu_id={menu.id}&{self._form_url(production)}"

    def _action_name(self, lang):
        return self.env.ref("deltatech_import_lines.action_import_lines_wizard").with_context(lang=lang).name

    def _dialog_shot(self, production, name, wizard, highlight):
        return {
            "url": self._mo_url(production),
            "name": name,
            "wait": ".o_form_view",
            "eval": open_wizard_js(wizard, self._action_name(wizard.env.lang)),
            "eval_wait": 2000,
            "settle": 1500,
            "highlight": highlight,
        }

    def _shots(self, lang):
        draft = self._production(f"DEBITARE-{lang}")
        wizards = {step: self._prepared(draft, lang, step) for step in ("file", "map", "preview")}
        self.env.flush_all()
        before = [
            {
                "url": self._mo_url(draft),
                "name": "01_comanda_buton_import.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": [f"button[name='{self.env.ref('deltatech_import_lines.action_import_lines_wizard').id}']"],
            },
            self._dialog_shot(
                draft,
                "02_asistent_fisier.png",
                wizards["file"],
                [
                    ".modal div[name='file']",
                    ".modal div[name='has_header']",
                    ".modal div[name='match_by']",
                    ".modal button[name='action_load']",
                ],
            ),
            self._dialog_shot(
                draft,
                "03_asistent_coloane.png",
                wizards["map"],
                [".modal div[name='column_ids']", ".modal button[name='action_preview']"],
            ),
            self._dialog_shot(
                draft,
                "04_asistent_previzualizare.png",
                wizards["preview"],
                [".modal .alert-warning", ".modal div[name='skip_errors']", ".modal button[name='action_import']"],
            ),
        ]
        return draft, wizards["preview"], before

    def _capture(self, lang):
        draft, preview, before = self._shots(lang)
        self.capture_screenshots(before, lang=lang)
        # planificatorul omite rândurile cu erori și importă
        preview.skip_errors = True
        preview.action_import()
        # a doua comandă, confirmată: se adaugă mânerele
        confirmed = self._production(f"MANERE-{lang}")
        confirmed.action_confirm()
        extra = self._wizard(confirmed, [["Cod", "Cantitate"], ["MAN-01", 8]], "manere.xlsx", lang)
        extra.action_load()
        extra.action_preview()
        extra.action_import()
        self.env.flush_all()
        self.capture_screenshots(
            [
                {
                    "url": self._mo_url(draft),
                    "name": "05_componente_importate.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": ["div[name='move_raw_ids'] .o_list_renderer"],
                },
                {
                    "url": self._mo_url(confirmed),
                    "name": "06_comanda_confirmata.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": ["div[name='state']", "div[name='move_raw_ids'] .o_list_renderer"],
                },
            ],
            lang=lang,
        )

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    # ------------------------------------------------------------------
    # GIF demo (pagina de Apps e în engleză)
    # ------------------------------------------------------------------
    def _gif_steps(self):
        # asistentul se deschide direct la previzualizare, pregătit pe server (ca la capturi)
        production = self._production("CUT-LIST")
        wizard = self._prepared(production, "en_US", "preview")
        self.env.flush_all()
        return [
            {"goto": self._mo_url(production), "wait": ".o_form_view"},
            {"caption": "The cutting list arrives as a spreadsheet"},
            {
                "move": f"button[name='{self.env.ref('deltatech_import_lines.action_import_lines_wizard').id}']",
                "hold": 1500,
            },
            {"eval": open_wizard_js(wizard, self._action_name("en_US"))},
            {"wait": ".modal div[name='row_ids']", "hold": 600},
            {"caption": "Each row is matched to a component"},
            {"move": ".modal div[name='row_ids'] .o_list_renderer", "hold": 2200},
            {"caption": "The product to produce is refused"},
            {"move": ".modal .alert-warning", "hold": 2200},
            {"caption": "The valid rows become components"},
            {"click": ".modal div[name='skip_errors'] input", "hold": 600},
            {"click": ".modal button[name='action_import']", "wait_after": "body:not(:has(.modal))"},
            {"goto": self._mo_url(production), "wait": "div[name='move_raw_ids'] .o_data_row"},
            {"move": "div[name='move_raw_ids'] .o_list_renderer", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
