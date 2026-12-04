# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Import linii în cererea de ofertă" — generate în timpul testelor,
# pe compania „Demo Achiziții SRL" în RON: în RO pentru fișă, în EN pentru readme/USAGE.md, plus
# GIF-ul demo (EN) pentru pagina de Apps.
#
# Asistentul se pregătește pe server (fișier încărcat, coloane mapate, previzualizare) și se
# deschide peste cererea de ofertă cu serviciul de acțiuni, ca dialogul pe care îl vede achizitorul.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_import_lines_purchase,deltatech_doc_screenshots \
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


def open_action_js(action):
    """JS care deschide o acțiune (asistentul pregătit pe server) ca dialog peste pagina curentă."""
    return (
        "(async () => {"
        f"await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)});"
        "await new Promise((r) => setTimeout(r, 1500));"
        "document.activeElement && document.activeElement.blur();"
        "})()"
    )


RELOAD_JS = (
    "(async () => {"
    "await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({type: 'ir.actions.client', tag: 'soft_reload'});"
    "await new Promise((r) => setTimeout(r, 1200));"
    "})()"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestImportLinesPurchaseScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_import_lines_purchase"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None or openpyxl is None:
            raise unittest.SkipTest("deltatech_doc_screenshots sau openpyxl indisponibil")
        super().setUpClass()
        env = cls.env
        cls.prepare_ro_company(name="Demo Achiziții SRL")
        admin = env.ref("base.user_admin")
        admin.group_ids = [Command.link(env.ref("purchase.group_purchase_manager").id)]

        # baza fără plan de conturi RO: moneda RON, TVA 21% pe produse
        # GIF-ul apasă Următorul/Previzualizare în browser, ca utilizator obișnuit: cititorul de fișiere al
        # asistentului șterge înregistrarea base_import.import, pe care niciun grup nu are voie s-o șteargă
        # (AccessError în interfață). Până la corectarea în deltatech_import_lines, dreptul se dă doar în test.
        env["ir.model.access"].create(
            {
                "name": "fise_screenshots: base_import.import unlink",
                "model_id": env.ref("base_import.model_base_import_import").id,
                "group_id": env.ref("base.group_user").id,
                "perm_read": True,
                "perm_write": True,
                "perm_create": True,
                "perm_unlink": True,
            }
        )
        cls.ron = env.ref("base.RON")
        cls.ron.active = True
        env["res.currency.rate"].search([("currency_id", "=", cls.ron.id)]).unlink()
        env["res.currency.rate"].create({"currency_id": cls.ron.id, "rate": 1.0, "name": "2020-01-01"})
        tax_group = env["account.tax.group"].create({"name": "TVA 21%"})
        purchase_tax = env["account.tax"].create(
            {"name": "TVA 21%", "amount": 21.0, "type_tax_use": "purchase", "tax_group_id": tax_group.id}
        )
        taxes = {"supplier_taxes_id": [Command.set(purchase_tax.ids)]}
        cls.vendor = env["res.partner"].create({"name": "Furnizor Exemplu SRL", "is_company": True})
        cls.other_vendor = env["res.partner"].create({"name": "Alt Furnizor SRL", "is_company": True})
        product = env["product.product"]
        cls.cabinet = product.create(
            {
                "name": "Dulap arhivă",
                "default_code": "DA-03",
                **taxes,
                "seller_ids": [
                    Command.create(
                        {
                            "partner_id": cls.vendor.id,
                            "product_code": "F-7710",
                            "price": 820.0,
                            "currency_id": cls.ron.id,
                        }
                    ),
                    Command.create(
                        {
                            "partner_id": cls.other_vendor.id,
                            "product_code": "G-500",
                            "price": 845.0,
                            "currency_id": cls.ron.id,
                        }
                    ),
                ],
            }
        )
        cls.board = product.create(
            {
                "name": "Placă PAL 18 mm",
                "default_code": "PAL-18",
                **taxes,
                "seller_ids": [
                    Command.create(
                        {
                            "partner_id": cls.vendor.id,
                            "product_code": "F-2018",
                            "price": 96.0,
                            "currency_id": cls.ron.id,
                        }
                    )
                ],
            }
        )
        cls.seller = cls.cabinet.seller_ids.filtered(lambda s: s.partner_id == cls.vendor)
        env.flush_all()

    # ------------------------------------------------------------------
    # fișier și asistent
    # ------------------------------------------------------------------
    @staticmethod
    def _xlsx(rows):
        book = openpyxl.Workbook()
        for row in rows:
            book.active.append(row)
        buffer = io.BytesIO()
        book.save(buffer)
        return base64.b64encode(buffer.getvalue())

    @staticmethod
    def _rows(lang="ro_RO"):
        """Oferta furnizorului; pentru capturile EN (pagina de Apps), cu antetul în engleză."""
        if lang == "en_US":
            return [
                ["Item code", "Name", "Qty", "Price"],
                ["F-7710", "Metal archive cabinet", 5, None],
                ["F-2018", "Melamine chipboard 18 mm", 40, 92.5],
                ["G-500", "Archive cabinet", 3, None],
            ]
        return [
            ["Cod articol", "Denumire", "Cant.", "Preț"],
            ["F-7710", "Dulap arhivă metalic", 5, None],
            ["F-2018", "PAL melaminat 18 mm", 40, 92.5],
            ["G-500", "Dulap arhivă", 3, None],
        ]

    def _wizard(self, order, rows, file_name="oferta_furnizor.xlsx"):
        ctx = {"active_model": order._name, "active_id": order.id}
        values = {"file": self._xlsx(rows), "file_name": file_name, "match_by": "vendor_code"}
        return self.env[WIZARD].with_context(**ctx).create(values)

    def _map(self, wizard):
        """Coloanele ca după pasul de mapare: codul furnizorului pe Produs, ținta Descriere golită pe denumire."""
        wizard.action_load()
        for column in wizard.column_ids:
            column.target = {1: "product", 3: "quantity", 4: "price_unit"}.get(column.column_index)

    def _action_name(self, lang):
        return self.env.ref("deltatech_import_lines.action_import_lines_wizard").with_context(lang=lang).name

    def _wizard_action(self, wizard, lang):
        return {
            "type": "ir.actions.act_window",
            "res_model": WIZARD,
            "res_id": wizard.id,
            "views": [[False, "form"]],
            "target": "new",
            "name": self._action_name(lang),
            "context": {"import_lines_model": wizard.res_model, "dialog_size": "extra-large"},
        }

    def _order_url(self, order):
        action = self.env.ref("purchase.purchase_rfq")
        menu = self.env.ref("purchase.menu_purchase_rfq")
        return f"action={action.id}&menu_id={menu.id}&id={order.id}&model=purchase.order&view_type=form"

    def _import_button(self):
        return f"button[name='{self.env.ref('deltatech_import_lines.action_import_lines_wizard').id}']"

    def _dialog_shot(self, order, name, wizard, lang, highlight):
        return {
            "url": self._order_url(order),
            "name": name,
            "wait": ".o_form_view",
            "eval": open_action_js(self._wizard_action(wizard, lang)),
            "eval_wait": 2000,
            "settle": 1500,
            "highlight": highlight,
        }

    def _capture(self, lang):
        env = self.env
        order = env["purchase.order"].create({"partner_id": self.vendor.id, "currency_id": self.ron.id})
        rows = self._rows(lang)
        file_name = {"ro_RO": "oferta_furnizor.xlsx", "en_US": "vendor_offer.xlsx"}[lang]
        mapping_name = {"ro_RO": "Oferte Furnizor Exemplu", "en_US": "Furnizor Exemplu offers"}[lang]
        wizard_file = self._wizard(order, rows, file_name)
        wizard_map = self._wizard(order, rows, file_name)
        self._map(wizard_map)
        wizard_map.write({"mapping_name": mapping_name, "mapping_for_partner": True})
        wizard_preview = self._wizard(order, rows, file_name)
        self._map(wizard_preview)
        wizard_preview.action_preview()
        env.flush_all()
        self.capture_screenshots(
            [
                {
                    "url": f"action={env.ref('product.product_supplierinfo_type_action').id}"
                    f"&menu_id={env.ref('purchase.menu_product_pricelist_action2_purchase').id}"
                    f"&id={self.seller.id}&model=product.supplierinfo&view_type=form",
                    "name": "01_cod_produs_furnizor.png",
                    "wait": ".o_form_view",
                    "settle": 1500,
                    "highlight": ["div[name='partner_id']", "div[name='product_code']"],
                },
                {
                    "url": self._order_url(order),
                    "name": "02_cerere_oferta_buton_import.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": [self._import_button()],
                },
                self._dialog_shot(
                    order,
                    "03_asistent_cod_furnizor.png",
                    wizard_file,
                    lang,
                    [".modal div[name='file']", ".modal div[name='match_by']", ".modal button[name='action_load']"],
                ),
                self._dialog_shot(
                    order,
                    "04_asistent_coloane.png",
                    wizard_map,
                    lang,
                    [
                        ".modal div[name='column_ids']",
                        ".modal div[name='mapping_name']",
                        ".modal div[name='mapping_for_partner']",
                        ".modal button[name='action_preview']",
                    ],
                ),
                self._dialog_shot(
                    order,
                    "05_asistent_previzualizare.png",
                    wizard_preview,
                    lang,
                    [
                        ".modal .alert-warning",
                        ".modal div[name='row_ids']",
                        ".modal div[name='skip_errors']",
                        ".modal button[name='action_import']",
                    ],
                ),
            ],
            lang=lang,
        )
        # achizitorul salvează maparea pe furnizor, omite rândul negăsit și importă
        wizard_map.action_save_mapping()
        mapping = wizard_map.mapping_id
        wizard_preview.skip_errors = True
        wizard_preview.action_import()
        env.flush_all()
        mapping_action = env.ref("deltatech_import_lines.action_import_lines_mapping")
        mapping_menu = env.ref("deltatech_import_lines_purchase.menu_import_lines_mapping")
        self.capture_screenshots(
            [
                {
                    "url": self._order_url(order),
                    "name": "06_cerere_oferta_linii_importate.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": ["div[name='order_line'] .o_list_renderer"],
                },
                {
                    "url": f"action={mapping_action.id}&menu_id={mapping_menu.id}&id={mapping.id}"
                    "&model=import.lines.mapping&view_type=form",
                    "name": "07_mapare_furnizor.png",
                    "wait": ".o_form_view",
                    "settle": 1500,
                    "highlight": ["div[name='partner_id']", "div[name='match_by']", "div[name='column_ids']"],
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
        order = self.env["purchase.order"].create({"partner_id": self.vendor.id, "currency_id": self.ron.id})
        rows = [
            ["Code", "Qty"],
            ["F-7710", 5],
            ["F-2018", 40],
            ["G-500", 3],
        ]
        wizard = self._wizard(order, rows, "vendor_offer.xlsx")
        self.env.flush_all()
        return [
            {"goto": self._order_url(order), "wait": ".o_form_view"},
            {"caption": "The vendor sends its offer with its own codes", "move": self._import_button(), "hold": 900},
            {"eval": open_action_js(self._wizard_action(wizard, "en_US"))},
            {"wait": ".modal button[name='action_load']", "move": ".modal div[name='match_by']", "hold": 900},
            {"caption": "Products are matched by the vendor product code", "hold": 1500},
            {"click": ".modal button[name='action_load']", "wait_after": ".modal div[name='column_ids']"},
            {"hold": 1200},
            {"caption": "Codes of other vendors are not found"},
            {"click": ".modal button[name='action_preview']", "wait_after": ".modal div[name='row_ids']"},
            {"hold": 2200},
            {"click": ".modal div[name='skip_errors'] input", "hold": 800},
            {"caption": "Prices come from the vendor pricelist"},
            {"click": ".modal button[name='action_import']", "hold": 600},
            # dialogul deschis din eval nu reîncarcă singur documentul, ca butonul din antet
            {"eval": RELOAD_JS},
            {"wait": "div[name='order_line'] .o_data_row", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
