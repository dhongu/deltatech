# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Paleți adăugați automat pe comenzile de vânzare" — generate în
# timpul testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo pentru Apps (EN).
#
# Fluxul: categoria de produse a paleților (bifa Palet), paletizarea pe produs (produsul palet și
# cantitatea minimă), linia de palet adăugată automat pe comandă, butonul de pe factură și
# situația paleților clientului (analiza vânzărilor).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sale_pallet,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_pallet:TestSalePalletScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import Form, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# celula Cantitate a unei linii de comandă: prima coloană numerică după mânerul de ordonare
# (celulele needitate se citesc ca text, fără `div[name=...]`)
QTY_CELL = "td.o_list_number:not(.o_handle_cell):not(td.o_list_number:not(.o_handle_cell) ~ *)"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSalePalletScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_pallet"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        admin = env.ref("base.user_admin")
        for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager", "account.group_account_invoice"):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
        # lista de prețuri implicită a fost creată în USD, înaintea trecerii companiei pe RON
        pricelists = env["product.pricelist"].search([])
        pricelists.currency_id = env.company.currency_id
        for pricelist in pricelists:
            pricelist.update_field_translations("name", {"ro_RO": "Prețuri de listă", "en_US": "Public prices"})
        # conturile de venit RO: 707 pentru mărfuri, 708 pentru ambalajele (paleții) vândute
        income_707 = cls._income_account("707000", "Venituri din vânzarea mărfurilor", "Revenue from sale of goods")
        income_708 = cls._income_account("708000", "Venituri din activități diverse", "Revenue from other activities")
        # categoria paleților: bifa Palet o folosește butonul de pe factură
        cls.pallet_categ = env["product.category"].create({"name": "Paleți", "pallet": True})
        cls.pallet_categ.update_field_translations("name", {"ro_RO": "Paleți", "en_US": "Pallets"})
        cls.pallet = cls._create_product(
            "Palet EURO",
            "EURO pallet",
            "PAL-EURO",
            45.0,
            standard_price=30.0,
            categ_id=cls.pallet_categ.id,
            property_account_income_id=income_708.id,
        )
        # cărămida: 100 de bucăți umplu un palet
        cls.bricks = cls._create_product(
            "Cărămidă plină 240x115x63",
            "Solid brick 240x115x63",
            "CAR-240",
            2.5,
            pallet_product_id=cls.pallet.id,
            pallet_qty_min=100,
            standard_price=1.8,
            property_account_income_id=income_707.id,
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
        quant = env["stock.quant"]
        quant._update_available_quantity(cls.bricks, warehouse.lot_stock_id, 5000)
        quant._update_available_quantity(cls.pallet, warehouse.lot_stock_id, 100)
        cls.customer = env["res.partner"].create({"name": "Construct Alfa SRL", "city": "Ploiești"})

    @classmethod
    def _income_account(cls, code, name_ro, name_en):
        account = cls.env["account.account"].create({"code": code, "name": name_ro, "account_type": "income"})
        account.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return account

    @classmethod
    def _create_product(cls, name_ro, name_en, code, price, **extra):
        template = cls.env["product.template"].create(
            {
                "name": name_ro,
                "default_code": code,
                "type": "consu",
                "is_storable": True,
                "list_price": price,
                "sale_ok": True,
                "invoice_policy": "delivery",
                # fără taxe: sumele de pe comandă sunt chiar prețurile de vânzare
                "taxes_id": [Command.clear()],
                **extra,
            }
        )
        template.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return template.product_variant_id

    def _order(self, qty):
        """Comandă prin formular, ca să ruleze onchange-ul care adaugă linia de palet."""
        order_form = Form(self.env["sale.order"])
        order_form.partner_id = self.customer
        with order_form.order_line.new() as line:
            line.product_id = self.bricks
            line.product_uom_qty = qty
        return order_form.save()

    def _deliver(self, order):
        order.action_confirm()
        for picking in order.picking_ids:
            for move in picking.move_ids:
                move.quantity = move.product_uom_qty
                move.picked = True
            picking.button_validate()

    def _seed(self, lang):
        """Comenzile în limba clientului, ca descrierea liniilor să fie în limba capturii.

        - comanda veche: 150 de cărămizi (1 palet), livrată și facturată;
        - comanda nouă: 250 de cărămizi (2 paleți), livrată, încă nefacturată;
        - oferta în lucru: 250 de cărămizi, cu linia de palet adăugată automat.
        """
        self.customer.lang = lang
        old = self._order(150)
        self._deliver(old)
        self.invoice = old._create_invoices()
        self.invoice.action_post()
        self._deliver(self._order(250))
        self.quotation = self._order(250)
        self.env.flush_all()

    def _shots(self):
        categ_form = f"id={self.pallet_categ.id}&model=product.category&view_type=form"
        product_form = f"id={self.bricks.product_tmpl_id.id}&model=product.template&view_type=form"
        quotation_form = f"id={self.quotation.id}&model=sale.order&view_type=form"
        invoice_form = f"id={self.invoice.id}&model=account.move&view_type=form"
        return [
            # 1. categoria paleților, cu bifa Palet
            {
                "url": categ_form,
                "name": "01_categorie_palet.png",
                "wait": ".o_form_view",
                # logistica, evaluarea și conturile categoriei nu țin de flux (pe 19 sunt grupuri, nu tab-uri)
                "eval": "document.querySelectorAll('.o_form_sheet .o_notebook').forEach((e) => e.remove());"
                "document.querySelectorAll('.o_form_sheet .o_group')"
                ".forEach((g) => { if (!g.querySelector(\"div[name='pallet']\")) g.remove(); })",
                "highlight": ["div[name='pallet']"],
            },
            # 2. paletizarea pe produs: produsul palet, cantitatea pe palet și prețul pe palet
            {
                "url": product_form,
                "name": "02_produs_paletizare.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Inventar", "en_US": "Inventory"},
                "highlight": [
                    "div[name='pallet_product_id']",
                    "div[name='pallet_qty_min']",
                    "div[name='pallet_price']",
                ],
            },
            # 3. oferta: linia de palet adăugată automat, cu numărul de paleți plini
            {
                "url": quotation_form,
                "name": "03_comanda_linie_palet.png",
                "wait": ".o_form_view .o_data_row",
                "settle": 2000,
                # celulele listei taie bulina numerotată a evidențierii
                "eval": "document.querySelectorAll('.o_field_one2many td.o_data_cell')"
                ".forEach((e) => { e.style.overflow = 'visible'; })",
                "highlight": [
                    f".o_field_one2many .o_data_row:has-text('CAR-240') {QTY_CELL}",
                    f".o_field_one2many .o_data_row:has-text('PAL-EURO') {QTY_CELL}",
                ],
            },
            # 4. factura clientului, cu butonul care arată situația paleților
            {
                "url": invoice_form,
                "name": "04_factura_buton_paleti.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": ["button[name='show_pallets_status']"],
            },
            # 5. situația paleților clientului: livrați, facturați, pe preț
            {
                "url": invoice_form,
                "name": "05_situatie_paleti.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='show_pallets_status']",
                "wait_after": ".o_pivot table",
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):
        self._seed("ro_RO")
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True)

    def test_capture_usage(self):
        # pe 19 numele categoriei nu e traductibil: îl punem direct în engleză pentru capturile EN
        self.pallet_categ.name = "Pallets"
        self._seed("en_US")
        self.capture_screenshots(self._shots(), viewport=(1920, 1000), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        action = self.env.ref("sale.action_quotations_with_onboarding")
        menu = self.env.ref("sale.sale_menu_root")
        bricks_row = ".o_field_one2many .o_data_row:has-text('CAR-240')"
        pallet_row = ".o_field_one2many .o_data_row:has-text('PAL-EURO')"
        return [
            {
                "goto": f"action={action.id}&menu_id={menu.id}&id={self.quotation.id}&model=sale.order&view_type=form",
                "wait": pallet_row,
            },
            {"caption": "Bricks are sold by the pallet", "move": bricks_row, "hold": 1200},
            {"caption": "The pallet line was added by itself", "move": pallet_row, "hold": 1500},
            {"caption": "The customer now wants 400 bricks", "click": f"{bricks_row} {QTY_CELL}"},
            {
                "type": "400",
                "into": ".o_data_row.o_selected_row div[name='product_uom_qty'] input",
                "clear": True,
                "press": "Tab",
            },
            {
                "wait": f"{pallet_row} {QTY_CELL}:has-text('4.00')",
                "caption": "The pallet count follows: four full pallets",
                "move": pallet_row,
            },
            {"hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.customer.lang = "en_US"
        self.quotation = self._order(250)
        self.env.flush_all()
        self.capture_gif(self._gif_steps(), lang="en_US")
