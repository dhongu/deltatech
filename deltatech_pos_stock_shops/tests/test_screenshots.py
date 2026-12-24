# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Screenshots for the consultant sheet (RO) and readme/USAGE.md (EN): the setting on the register,
# the badge with the stock of the other shops and the filter bar, the "In other shops" filter, the
# product info popup limited to the shops and the popup shown when the register is offline.
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_pos_stock_shops,deltatech_doc_screenshots \
#       --test-tags=/deltatech_pos_stock_shops:TestPosStockShopsScreenshots --stop-after-init
import io
import unittest

from odoo import Command
from odoo.tests import tagged
from odoo.tools import BinaryBytes

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None

# Helpers run in the page: wait for an element, click it, find an element by its text.
JS_HELPERS = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const wait = async (sel, timeout = 20000) => {
        const start = Date.now();
        while (Date.now() - start < timeout) {
            const el = document.querySelector(sel);
            if (el) { return el; }
            await sleep(100);
        }
        throw new Error('Not found: ' + sel);
    };
    const click = async (sel) => { (await wait(sel)).click(); await sleep(700); };
"""

OPEN_REGISTER = """
    const openBtn = document.querySelector('.open-register-btn');
    if (openBtn) { openBtn.click(); }
    await wait('.product-screen .product-stock-tag', 40000);
    await sleep(1000);
"""

FILTER_OTHER_SHOPS = """
    await click(".o_pos_shop_stock_filter button[data-filter='shops']");
"""

# The Info button lives in the Actions dialog (the "more" button) and needs a selected order line.
OPEN_INFO = """
    await click("article[data-product-id='%(tmpl)s']");
    await click('.more-btn');
    await click('.control-buttons-modal button:has([data-icon="info"])');
"""

# What the register does when the server cannot be reached: the data service throws a
# ConnectionLostError before sending anything.
GO_OFFLINE = """
    window.posmodel.data.network.offline = true;
"""

# name, price without VAT, quantity in Magazin Centru / Magazin Nord / Magazin Sud / Depozit central,
# colour of the product picture
PRODUCTS = [
    ("Cafea boabe 1 kg", 74.30, (25, 10, 2, 200), (111, 78, 55)),
    ("Ceai verde 100 g", 15.29, (8, 0, 0, 0), (76, 140, 74)),
    ("Ciocolată neagră 100 g", 10.66, (0, 6, 4, 0), (70, 45, 35)),
    ("Miere poliflora 500 g", 25.21, (3, 0, 5, 0), (214, 160, 40)),
    ("Zahăr 1 kg", 5.29, (0, 0, 0, 50), (96, 92, 84)),
]


def _picture(colour):
    from PIL import Image  # noqa: PLC0415

    buffer = io.BytesIO()
    Image.new("RGB", (400, 300), colour).save(buffer, format="PNG")
    return BinaryBytes(buffer.getvalue())


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPosStockShopsScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_pos_stock_shops"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Magazin Demo SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "name": "Ana Popescu"})
        pos_manager = env.ref("point_of_sale.group_pos_manager")
        stock_manager = env.ref("stock.group_stock_manager")
        admin.group_ids = [Command.link(pos_manager.id), Command.link(stock_manager.id)]
        env.user.sudo().group_ids = [Command.link(pos_manager.id), Command.link(stock_manager.id)]

        Warehouse = env["stock.warehouse"]
        centre = Warehouse.search([("company_id", "=", company.id)], limit=1)
        centre.name = "Magazin Centru"
        north = Warehouse.create({"name": "Magazin Nord", "code": "MNRD", "company_id": company.id})
        south = Warehouse.create({"name": "Magazin Sud", "code": "MSUD", "company_id": company.id})
        # a warehouse without a register: never listed as a shop unless chosen on the register
        central = Warehouse.create({"name": "Depozit central", "code": "DCEN", "company_id": company.id})
        warehouses = (centre, north, south, central)

        tax = cls.company_data["default_tax_sale"]
        cls.products = env["product.product"]
        for name, price, quantities, colour in PRODUCTS:
            product = env["product.product"].create(
                {
                    "name": name,
                    "list_price": price,
                    "type": "consu",
                    "is_storable": True,
                    "available_in_pos": True,
                    "company_id": company.id,
                    "taxes_id": [Command.set(tax.ids)],
                    "image_1920": _picture(colour),
                }
            )
            for warehouse, qty in zip(warehouses, quantities, strict=True):
                if qty:
                    env["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, qty)
            cls.products |= product
        env["product.product"].create(
            {
                "name": "Pungă hârtie",
                "list_price": 0.41,
                "type": "consu",
                "available_in_pos": True,
                "company_id": company.id,
                "taxes_id": [Command.set(tax.ids)],
                "image_1920": _picture((214, 190, 150)),
            }
        )

        # the registers of the other shops: their warehouses are the default "other shops"
        for warehouse in (north, south):
            env["pos.config"].create({"name": warehouse.name, "picking_type_id": warehouse.pos_type_id.id})
        card = env["pos.payment.method"].create(
            {"name": "Card", "type": "bank", "journal_id": cls.company_data["default_journal_bank"].id}
        )
        cls.config = env["pos.config"].create(
            {
                "name": "Magazin Centru",
                "picking_type_id": centre.pos_type_id.id,
                "payment_method_ids": [Command.set(card.ids)],
                "iface_tax_included": "total",
                "display_stock": True,
                "display_price": True,
                "stock_badge_quantity": "on_hand",
                "display_shop_stock": True,
            }
        )
        cls.config.open_ui()
        cls.config.current_session_id.set_opening_control(0, "")
        # the settings page opens on the last modified register: make it this one
        cls.config.flush_recordset()
        cls.env.cr.execute(
            "UPDATE pos_config SET write_date = write_date + interval '1 minute' WHERE id = %s", [cls.config.id]
        )
        cls.config.invalidate_recordset(["write_date"])

    def _pos(self, name, body="", highlight=None):
        shot = {
            "path": f"/pos/ui/{self.config.id}",
            "name": name,
            "wait": ".open-register-btn, .product-screen",
            "timeout": 60000,
            "eval": "async () => {" + JS_HELPERS + OPEN_REGISTER + body + "}",
            "eval_wait": 500,
            "settle": 1000,
        }
        if highlight:
            shot["highlight"] = highlight
        return shot

    def _card(self, product, part=""):
        return f"article[data-product-id='{product.product_tmpl_id.id}'] {part}".strip()

    def _shots(self):
        coffee, _tea, chocolate, honey, _sugar = self.products
        settings = self.env.ref("point_of_sale.action_pos_configuration").id
        pos_menu = self.env.ref("point_of_sale.menu_point_root").id
        return [
            {
                "url": f"action={settings}&menu_id={pos_menu}&model=res.config.settings&view_type=form",
                "name": "01_setari_alte_magazine.png",
                "wait": ".o_form_view div[name='pos_display_shop_stock']",
                "timeout": 60000,
                "eval": "document.querySelector(\"div[name='pos_display_shop_stock']\")"
                ".scrollIntoView({block: 'center'})",
                "highlight": [
                    "div:has(> div[name='pos_display_shop_stock'])",
                    "div:has(> div[name='pos_stock_shop_warehouse_ids'])",
                ],
                "settle": 2500,
            },
            self._pos(
                "02_pos_badge_alte_magazine.png",
                highlight=[self._card(coffee, ".product-stock-tag"), self._card(chocolate, ".product-stock-tag")],
            ),
            self._pos(
                "03_pos_filtru_alte_magazine.png",
                FILTER_OTHER_SHOPS,
                highlight=[
                    ".o_pos_shop_stock_filter button[data-filter='shops']",
                    self._card(chocolate, ".product-stock-tag"),
                ],
            ),
            self._pos(
                "04_pos_info_stoc_magazine.png",
                OPEN_INFO % {"tmpl": coffee.product_tmpl_id.id} + "await wait('.section-inventory');",
                highlight=[".section-inventory"],
            ),
            self._pos(
                "05_pos_stoc_fara_conexiune.png",
                GO_OFFLINE + OPEN_INFO % {"tmpl": honey.product_tmpl_id.id} + "await wait('.o_pos_shop_stock_popup');",
                highlight=[".o_pos_shop_stock_popup"],
            ),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 720), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 720), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        coffee, _tea, chocolate, _honey, _sugar = self.products
        return [
            {
                "path": f"/pos/ui/{self.config.id}",
                "wait": ".open-register-btn, .product-screen",
                "timeout": 60000,
            },
            {"click": ".open-register-btn", "wait_after": ".product-screen .product-stock-tag"},
            {
                "caption": "Under the stock here, in blue: the other shops",
                "move": self._card(coffee, ".product-stock-tag"),
                "hold": 2500,
            },
            {
                "caption": "One tap lists what the other shops have",
                "click": ".o_pos_shop_stock_filter button[data-filter='shops']",
                "hold": 2200,
            },
            {
                "caption": "None left here, but 10 in the other shops",
                "move": self._card(chocolate, ".product-stock-tag"),
                "hold": 2500,
            },
            {
                "caption": "A second tap shows every product again",
                "click": ".o_pos_shop_stock_filter button[data-filter='shops']",
                "hold": 1500,
            },
            {"click": self._card(coffee), "hold": 600},
            {"click": ".more-btn", "wait_after": ".control-buttons-modal", "hold": 500},
            {
                "caption": "The product info lists only the shops",
                "click": ".control-buttons-modal button:has([data-icon='info'])",
                "wait_after": ".section-inventory",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # deltatech has only the EN page on the Apps Store: static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
