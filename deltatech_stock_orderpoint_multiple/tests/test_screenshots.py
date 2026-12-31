# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Capturile fișei consultant (RO) și ale readme/USAGE.md (EN), vezi `deltatech_doc_screenshots`.

Se rulează doar la cerere, pe o bază cu `purchase_stock` și `l10n_ro` instalate (comanda e în fișă).
"""

import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

LIST = ".o_data_row"
COLUMNS_BUTTON = "button:has(.o_optional_columns_dropdown_toggle)"

# coloana „Cantitate multiplu” e opțională și ascunsă implicit: o bifează ca operatorul, din butonul de coloane
SHOW_COLUMN = """
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    if (!document.querySelector("th[data-name='qty_multiple']")) {
        document.querySelector("button:has(.o_optional_columns_dropdown_toggle)").click();
        await wait(500);
        document.querySelector("input[name='qty_multiple']").click();
        await wait(500);
        document.querySelector("button:has(.o_optional_columns_dropdown_toggle)").click();
        await wait(500);
    }
"""

# scrie o valoare în coloana multiplului, pe rândul produsului
TYPE_MULTIPLE = """
    const row = [...document.querySelectorAll(".o_data_row")].find((r) => r.textContent.includes("%s"));
    row.querySelector("td[name='qty_multiple']").click();
    await wait(800);
    const input = document.querySelector(".o_selected_row td[name='qty_multiple'] input");
    input.value = "%s";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    await wait(1200);
"""

SAVE = """
    document.querySelector(".o_list_button_save").click();
    await wait(1500);
"""


def _js(*parts):
    return "async () => {" + "".join(parts) + "}"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestOrderpointMultipleScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_stock_orderpoint_multiple"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots nu este disponibil")
        super().setUpClass()
        if "purchase.order" not in cls.env:
            raise unittest.SkipTest("capturile au nevoie de purchase_stock")
        cls.prepare_ro_company(name="Exemplu Distribuție SRL")
        # planul de conturi RO, ca oferta să aibă TVA-ul românesc
        cls.env["account.chart.template"].try_loading("ro", company=cls.env.company, install_demo=False)
        admin = cls.env.ref("base.user_admin")
        admin.group_ids = [
            (4, cls.env.ref("stock.group_stock_manager").id),
            (4, cls.env.ref("purchase.group_purchase_manager").id),
        ]
        # doar regulile din exemplu pe ecran
        cls.env["stock.warehouse.orderpoint"].search([]).action_archive()
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.warehouse.name = "Depozit Central"
        cls.vendor = cls.env["res.partner"].create({"name": "Ambalaje Carpați SRL", "is_company": True})
        cls.box = cls._rule("Cutie carton 40x30x20", stock=62, qty_min=100, qty_max=1200, multiple=0)
        cls._rule("Bandă adezivă 48 mm", stock=0, qty_min=5, qty_max=6, multiple=10)
        cls._rule("Folie stretch 500 mm", stock=0, qty_min=0, qty_max=0, multiple=100, demand=38)
        cls._rule("Etichetă termică 100x150", stock=4, qty_min=10, qty_max=25, multiple=0)
        cls.env.flush_all()

    @classmethod
    def _rule(cls, name, stock, qty_min, qty_max, multiple, demand=0):
        product = cls.env["product.product"].create(
            {
                "name": name,
                "is_storable": True,
                "seller_ids": [(0, 0, {"partner_id": cls.vendor.id, "price": 3.5, "min_qty": 0})],
            }
        )
        location = cls.warehouse.lot_stock_id
        if stock:
            cls.env["stock.quant"]._update_available_quantity(product, location, stock)
        if demand:
            move = cls.env["stock.move"].create(
                {
                    "product_id": product.id,
                    "product_uom_qty": demand,
                    "location_id": location.id,
                    "location_dest_id": cls.env.ref("stock.stock_location_customers").id,
                    "picking_type_id": cls.warehouse.out_type_id.id,
                }
            )
            move._action_confirm()
        return cls.env["stock.warehouse.orderpoint"].create(
            {
                "product_id": product.id,
                "warehouse_id": cls.warehouse.id,
                "location_id": location.id,
                "product_min_qty": qty_min,
                "product_max_qty": qty_max,
                "qty_multiple": multiple,
                "trigger": "manual",
            }
        )

    def _capture(self, **kwargs):
        action = self.env.ref("stock.action_replenishment").id  # acțiunea din meniu, cu filtrele ei
        url = f"action={action}"
        box = "tr:has-text('Cutie carton')"
        self.capture_screenshots(
            [
                {
                    "url": url,
                    "name": "01_coloana_multiplu.png",
                    "wait": LIST,
                    "click_btn": COLUMNS_BUTTON,
                    "wait_after": "input[name='qty_multiple']",
                    "highlight": [COLUMNS_BUTTON, ".dropdown-item:has(input[name='qty_multiple'])"],
                },
                {
                    "url": url,
                    "name": "02_multiplu_completat.png",
                    "wait": LIST,
                    "eval": _js(SHOW_COLUMN, TYPE_MULTIPLE % ("Cutie carton", "100")),
                    "highlight": f"{box} >> td[name='qty_multiple']",
                },
                {
                    "url": url,
                    "name": "03_cantitati_rotunjite.png",
                    "wait": LIST,
                    "eval": _js(SHOW_COLUMN, TYPE_MULTIPLE % ("Cutie carton", "100"), SAVE),
                    "highlight": ["th[data-name='qty_multiple']", "th[data-name='qty_to_order']"],
                },
                {
                    "url": url,
                    "name": "04_valoare_negativa.png",
                    "wait": LIST,
                    "eval": _js(SHOW_COLUMN, TYPE_MULTIPLE % ("Bandă adezivă", "-5"), SAVE),
                    "settle": 3000,
                },
            ],
            viewport=(1920, 560),
            **kwargs,
        )
        # „Comandă” pe regula cutiilor, cu multiplul salvat din interfață la captura 3
        self.box.invalidate_recordset()
        self.assertEqual(self.box.qty_multiple, 100)
        self.assertEqual(self.box.qty_to_order, 1100)
        self.box.action_replenish()
        order = self.env["purchase.order"].search([("partner_id", "=", self.vendor.id)], limit=1)
        self.assertEqual(order.order_line.product_qty, 1100)
        self.capture_screenshots(
            [
                {
                    "url": f"id={order.id}&model=purchase.order&view_type=form",
                    "name": "05_cerere_oferta.png",
                    "wait": ".o_form_view .o_data_row",
                    "highlight": ".o_data_row td[name='product_qty']",
                }
            ],
            **kwargs,
        )

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")
