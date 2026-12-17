# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Import și export al liniilor comenzii de achiziție din / în Excel",
# generate în timpul testelor, pe compania „Demo Achiziții SRL" în RON: în RO pentru fișă, în EN
# pentru readme/USAGE.md.
#
# Ferestrele de import și export se pregătesc pe server (fișier încărcat, opțiuni bifate, export
# făcut) și se deschid peste cererea de ofertă cu serviciul de acțiuni, ca dialogul pe care îl vede
# achizitorul.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_purchase_xls,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import io
import json
import unittest

from odoo import Command
from odoo.tests import tagged
from odoo.tools.binary import BinaryBytes

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

try:
    import openpyxl
except ImportError:
    openpyxl = None


def open_action_js(action):
    """JS care deschide o acțiune (fereastra pregătită pe server) ca dialog peste pagina curentă."""
    return (
        "(async () => {"
        f"await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)});"
        "await new Promise((r) => setTimeout(r, 1500));"
        "document.activeElement && document.activeElement.blur();"
        "})()"
    )


# deschide meniul ⋮ al listei abia după ce formularul a dispărut, ca să nu apese meniul formularului
OPEN_LIST_MENU_JS = (
    "(async () => {"
    "for (let i = 0; i < 50; i++) {"
    "if (document.querySelector('.o_list_view') && !document.querySelector('.o_form_view')) break;"
    "await new Promise((r) => setTimeout(r, 200));"
    "}"
    "await new Promise((r) => setTimeout(r, 800));"
    "document.querySelector('.o_control_panel .o_cp_action_menus .dropdown-toggle').click();"
    "await new Promise((r) => setTimeout(r, 800));"
    "})()"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPurchaseXlsScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_purchase_xls"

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
        cls.ron = env.ref("base.RON")
        cls.ron.active = True
        env["res.currency.rate"].search([("currency_id", "=", cls.ron.id)]).unlink()
        env["res.currency.rate"].create({"currency_id": cls.ron.id, "rate": 1.0, "name": "2020-01-01"})
        tax_group = env["account.tax.group"].create({"name": "TVA 21%"})
        purchase_tax = env["account.tax"].create(
            {"name": "TVA 21%", "amount": 21.0, "type_tax_use": "purchase", "tax_group_id": tax_group.id}
        )
        taxes = {"supplier_taxes_id": [Command.set(purchase_tax.ids)], "is_storable": True}
        cls.vendor = env["res.partner"].create({"name": "Furnizor Exemplu SRL"})
        product = env["product.product"]

        def seller(code, name, price):
            values = {"partner_id": cls.vendor.id, "price": price, "currency_id": cls.ron.id}
            if code:
                values["product_code"] = code
            if name:
                values["product_name"] = name
            return [Command.create(values)]

        cls.cabinet = product.create(
            {
                "name": "Dulap arhivă",
                "default_code": "DA-03",
                **taxes,
                "seller_ids": seller("F-7710", "Dulap arhivă metalic", 820.0),
            }
        )
        cls.board = product.create(
            {"name": "Placă PAL 18 mm", "default_code": "PAL-18", **taxes, "seller_ids": seller("F-2018", "", 96.0)}
        )
        # produs fără cod de furnizor: se importă după codul intern
        cls.hinge = product.create({"name": "Balama aparentă", "default_code": "BAL-35", **taxes})
        env.flush_all()

    # ------------------------------------------------------------------
    # fișier și ferestre
    # ------------------------------------------------------------------
    @staticmethod
    def _readable(book):
        """Lățimi de coloană după conținut, ca tabelul din captură să nu taie textul."""
        sheet = book.worksheets[0]
        for column in sheet.columns:
            width = max(len(str(cell.value or "")) for cell in column)
            sheet.column_dimensions[column[0].column_letter].width = width + 3
        buffer = io.BytesIO()
        book.save(buffer)
        return buffer.getvalue()

    @classmethod
    def _xlsx(cls, rows):
        book = openpyxl.Workbook()
        for row in rows:
            book.active.append(row)
        return BinaryBytes(cls._readable(book))

    @staticmethod
    def _rows(lang="ro_RO"):
        """Oferta furnizorului, în formatul implicit al importului (aceleași coloane ca exportul)."""
        header = {
            "ro_RO": ["Cod furnizor", "Cod intern", "Denumire", "Cantitate", "Preț", "UM"],
            "en_US": ["Vendor code", "Internal code", "Name", "Qty", "Price", "UoM"],
        }[lang]
        return [
            header,
            ["F-7710", "DA-03", "Dulap arhivă metalic", 5, 815.0, ""],
            ["F-2018", "PAL-18", "Placă PAL 18 mm", 40, 92.5, ""],
            ["", "BAL-35", "Balama aparentă", 120, 3.2, ""],
        ]

    def _order_url(self, order):
        action = self.env.ref("purchase.purchase_rfq")
        menu = self.env.ref("purchase.menu_purchase_rfq")
        return f"action={action.id}&menu_id={menu.id}&id={order.id}&model=purchase.order&view_type=form"

    def _dialog_action(self, record, xmlid, lang):
        return {
            "type": "ir.actions.act_window",
            "res_model": record._name,
            "res_id": record.id,
            "views": [[False, "form"]],
            "target": "new",
            "name": self.env.ref(xmlid).with_context(lang=lang).name,
        }

    def _dialog_shot(self, order, name, action, highlight):
        return {
            "url": self._order_url(order),
            "name": name,
            "wait": ".o_form_view",
            "eval": open_action_js(action),
            "eval_wait": 2000,
            "settle": 1500,
            "highlight": highlight,
        }

    def _capture(self, lang):
        env = self.env
        rows = self._rows(lang)
        order = env["purchase.order"].create({"partner_id": self.vendor.id, "currency_id": self.ron.id})
        ctx = {"active_model": "purchase.order", "active_id": order.id}
        wizard = (
            env["import.purchase.line"]
            .with_context(**ctx)
            .create({"data_file": self._xlsx(rows), "filename": "oferta_furnizor.xlsx", "has_header": True})
        )
        env.flush_all()
        self.capture_screenshots(
            [
                self.xlsx_shot(self._xlsx(rows).content, "01_fisier_excel.png", lang=lang),
                {
                    "url": self._order_url(order),
                    "name": "02_cerere_oferta_actiuni.png",
                    "wait": ".o_form_view",
                    "click_btn": ".o_cp_action_menus .dropdown-toggle",
                    "wait_after": ".o-dropdown--menu",
                    "settle": 1500,
                    "highlight": {
                        "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Import linie achizitie')",
                        "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Import Purchase Line')",
                    },
                },
                self._dialog_shot(
                    order,
                    "03_fereastra_import.png",
                    self._dialog_action(wizard, "deltatech_purchase_xls.action_import_purchase_line", lang),
                    [
                        ".modal div[name='data_file']",
                        ".modal div[name='fields_list']",
                        ".modal div[name='has_header']",
                        ".modal button[name='do_import']",
                    ],
                ),
            ],
            lang=lang,
        )

        wizard.do_import()
        export = (
            env["export.purchase.line"]
            .with_context(active_model="purchase.order", active_ids=order.ids, lang=lang)
            .create({})
        )
        export.do_export()
        env.flush_all()
        self.capture_screenshots(
            [
                {
                    "url": self._order_url(order),
                    "name": "04_linii_importate.png",
                    "wait": ".o_form_view",
                    "settle": 2000,
                    "highlight": ["div[name='order_line'] .o_list_renderer"],
                },
                self._dialog_shot(
                    order,
                    "05_export_complet.png",
                    self._dialog_action(export, "deltatech_purchase_xls.action_working_days_export", lang),
                    [".modal div[name='data_file']"],
                ),
                self.xlsx_shot(
                    self._readable(openpyxl.load_workbook(io.BytesIO(export.data_file.content))),
                    "06_fisier_exportat.png",
                    lang=lang,
                ),
                {
                    "url": self._order_url(order),
                    "name": "07_lista_linii_comanda.png",
                    "wait": ".o_form_view",
                    "click_btn": "button[name='show_order_lines']",
                    "wait_after": ".o_list_view",
                    # meniul listei, cu importul standard din care se actualizează liniile
                    "eval": OPEN_LIST_MENU_JS,
                    "eval_wait": 1500,
                    "settle": 1500,
                    # „Importă" în RO, „Import" în EN
                    "highlight": ".o-dropdown--menu .o-dropdown-item:has-text('Import')",
                },
            ],
            lang=lang,
        )

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")
