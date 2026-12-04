# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Import linii în oferta de vânzare" — generate în timpul testelor,
# pe compania „Demo Vânzări SRL" în RON: în RO pentru fișă, în EN pentru readme/USAGE.md, plus
# GIF-ul demo (EN) pentru pagina de Apps.
#
# Asistentul se pregătește pe server (fișier încărcat, coloane mapate, previzualizare) și se
# deschide peste ofertă cu serviciul de acțiuni, ca dialogul pe care îl vede agentul de vânzări.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_import_lines_sale,deltatech_doc_screenshots \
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
class TestImportLinesSaleScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_import_lines_sale"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None or openpyxl is None:
            raise unittest.SkipTest("deltatech_doc_screenshots sau openpyxl indisponibil")
        super().setUpClass()
        env = cls.env
        cls.prepare_ro_company(name="Demo Vânzări SRL")
        admin = env.ref("base.user_admin")
        groups = env.ref("sales_team.group_sale_manager") | env.ref("sale.group_discount_per_so_line")
        admin.group_ids = [Command.link(group.id) for group in groups]

        # baza fără plan de conturi RO: moneda RON pe lista de prețuri, TVA 21% pe produse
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
        pricelist = env["product.pricelist"].create({"name": "Listă de prețuri RON", "currency_id": cls.ron.id})
        tax_group = env["account.tax.group"].create({"name": "TVA 21%"})
        sale_tax = env["account.tax"].create(
            {"name": "TVA 21%", "amount": 21.0, "type_tax_use": "sale", "tax_group_id": tax_group.id}
        )
        taxes = {"taxes_id": [Command.set(sale_tax.ids)]}
        cls.customer = env["res.partner"].create(
            {"name": "Client Exemplu SRL", "is_company": True, "property_product_pricelist": pricelist.id}
        )
        product = env["product.product"]
        cls.chair = product.create({"name": "Scaun birou", "default_code": "SC-01", "list_price": 450.0, **taxes})
        cls.table = product.create({"name": "Masă ședință", "default_code": "MS-02", "list_price": 1890.0, **taxes})
        cls.cabinet = product.create({"name": "Dulap arhivă", "default_code": "DA-03", "list_price": 1250.0, **taxes})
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
        """Fișierul clientului; pentru capturile EN (pagina de Apps), cu antetul în engleză."""
        header = {
            "ro_RO": ["Cod", "Denumire", "Cantitate", "Preț unitar", "Reducere", "U.M."],
            "en_US": ["Code", "Name", "Quantity", "Unit Price", "Discount", "UoM"],
        }[lang]
        return [
            header,
            ["SC-01", "Scaun birou", 12, None, None, None],
            ["MS-02", "Masă ședință", 2, 1750, 5, None],
            ["DA-03", "Dulap arhivă", 4, None, None, "kg"],
            ["SC-99", "Scaun vizitator", 6, None, None, None],
        ]

    def _wizard(self, order, rows, file_name="comanda_client.xlsx"):
        ctx = {"active_model": order._name, "active_id": order.id}
        values = {"file": self._xlsx(rows), "file_name": file_name}
        return self.env[WIZARD].with_context(**ctx).create(values)

    def _map(self, wizard):
        """Coloanele ca după pasul de mapare: agentul golește ținta Descriere, ghicită pe coloana de denumire."""
        wizard.action_load()
        wizard.column_ids.filtered(lambda c: c.column_index == 2).target = False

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
        action = self.env.ref("sale.action_quotations_with_onboarding")
        menu = self.env.ref("sale.menu_sale_quotations")
        return f"action={action.id}&menu_id={menu.id}&id={order.id}&model=sale.order&view_type=form"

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
        order = env["sale.order"].create({"partner_id": self.customer.id})
        rows = self._rows(lang)
        file_name = {"ro_RO": "comanda_client.xlsx", "en_US": "customer_order.xlsx"}[lang]
        mapping_name = {"ro_RO": "Comenzi Client Exemplu", "en_US": "Client Exemplu orders"}[lang]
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
                    "url": self._order_url(order),
                    "name": "01_oferta_buton_import.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": [self._import_button()],
                },
                self._dialog_shot(
                    order,
                    "02_asistent_fisier.png",
                    wizard_file,
                    lang,
                    [
                        ".modal div[name='file']",
                        ".modal div[name='match_by']",
                        ".modal button[name='action_load']",
                    ],
                ),
                self._dialog_shot(
                    order,
                    "03_asistent_coloane.png",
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
                    "04_asistent_previzualizare.png",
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
        # agentul salvează maparea pe client, omite rândurile cu erori și importă
        wizard_map.action_save_mapping()
        mapping = wizard_map.mapping_id
        wizard_preview.skip_errors = True
        wizard_preview.action_import()
        env.flush_all()
        mapping_action = env.ref("deltatech_import_lines.action_import_lines_mapping")
        mapping_menu = env.ref("deltatech_import_lines_sale.menu_import_lines_mapping")
        self.capture_screenshots(
            [
                {
                    "url": self._order_url(order),
                    "name": "05_oferta_linii_importate.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": ["div[name='order_line'] .o_list_renderer"],
                },
                {
                    "url": f"action={mapping_action.id}&menu_id={mapping_menu.id}&id={mapping.id}"
                    "&model=import.lines.mapping&view_type=form",
                    "name": "06_mapare_client.png",
                    "wait": ".o_form_view",
                    "settle": 1500,
                    "highlight": ["div[name='partner_id']", "div[name='column_ids']"],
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
        order = self.env["sale.order"].create({"partner_id": self.customer.id})
        rows = [
            ["Code", "Quantity", "Unit Price"],
            ["SC-01", 12, None],
            ["MS-02", 2, 1750],
            ["DA-03", 4, None],
            ["SC-99", 6, None],
        ]
        wizard = self._wizard(order, rows, "customer_order.xlsx")
        self.env.flush_all()
        return [
            {"goto": self._order_url(order), "wait": ".o_form_view"},
            {"caption": "The customer sends the order as a spreadsheet", "move": self._import_button(), "hold": 900},
            {"eval": open_action_js(self._wizard_action(wizard, "en_US"))},
            {"wait": ".modal button[name='action_load']", "hold": 1200},
            {"caption": "The columns are recognised from their titles"},
            {"click": ".modal button[name='action_load']", "wait_after": ".modal div[name='column_ids']"},
            {"hold": 1500},
            {"caption": "The preview flags the unknown product code"},
            {"click": ".modal button[name='action_preview']", "wait_after": ".modal div[name='row_ids']"},
            {"hold": 2200},
            {"caption": "Rows with errors are skipped"},
            {"click": ".modal div[name='skip_errors'] input", "hold": 800},
            {"caption": "Prices come from the pricelist or from the file"},
            {"click": ".modal button[name='action_import']", "hold": 600},
            # dialogul deschis din eval nu reîncarcă singur documentul, ca butonul din antet
            {"eval": RELOAD_JS},
            {"wait": "div[name='order_line'] .o_data_row", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
