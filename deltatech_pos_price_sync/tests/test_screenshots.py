# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Screenshots for the consultant sheet (RO) and readme/USAGE.md (EN): a receipt with the old price,
# the new sales price on the product form, and the same open register receiving the new price live,
# without a reload (the line added before keeps the old price, the new line takes the new one).
# Then a cost saved directly on the variant (product.product.standard_price) and the Product Info
# window of the open register showing it (#4106).
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_pos_price_sync,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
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

# Helpers run in the page: wait for an element, wait for a condition, click a product card.
JS_HELPERS = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const until = async (test, what, timeout = 20000) => {
        const start = Date.now();
        while (Date.now() - start < timeout) {
            const value = test();
            if (value) { return value; }
            await sleep(100);
        }
        throw new Error('Timeout: ' + what);
    };
    const wait = (sel, timeout) => until(() => document.querySelector(sel), sel, timeout);
"""

OPEN_REGISTER = """
    const openBtn = document.querySelector('.open-register-btn');
    if (openBtn) { openBtn.click(); }
    await wait('.product-screen article.product', 40000);
    await sleep(800);
"""

# name, sales price without VAT, colour of the product picture
PRODUCTS = [
    ("Cafea boabe 1 kg", 74.30, (111, 78, 55)),
    ("Ceai verde 100 g", 15.29, (76, 140, 74)),
    ("Ciocolată neagră 100 g", 10.66, (70, 45, 35)),
    ("Zahăr 1 kg", 5.29, (96, 92, 84)),
]
NEW_PRICE = 82.56
OLD_COST = 50.0
NEW_COST = 55.0


def _picture(colour):
    from PIL import Image  # noqa: PLC0415

    buffer = io.BytesIO()
    Image.new("RGB", (400, 300), colour).save(buffer, format="PNG")
    return BinaryBytes(buffer.getvalue())


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPosPriceSyncScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_pos_price_sync"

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
        product_manager = env.ref("product.group_product_manager")
        admin.group_ids = [Command.link(pos_manager.id), Command.link(product_manager.id)]
        env.user.sudo().group_ids = [Command.link(pos_manager.id), Command.link(product_manager.id)]

        tax = cls.company_data["default_tax_sale"]
        cls.products = env["product.product"]
        for name, price, colour in PRODUCTS:
            cls.products |= env["product.product"].create(
                {
                    "name": name,
                    "list_price": price,
                    "type": "consu",
                    "available_in_pos": True,
                    "company_id": company.id,
                    "taxes_id": [Command.set(tax.ids)],
                    "image_1920": _picture(colour),
                }
            )
        cls.coffee_variant = cls.products[0]
        cls.coffee_variant.standard_price = OLD_COST
        cls.coffee = cls.coffee_variant.product_tmpl_id

        card = env["pos.payment.method"].create(
            {"name": "Card", "type": "bank", "journal_id": cls.company_data["default_journal_bank"].id}
        )
        cls.config = env["pos.config"].create(
            {
                "name": "Magazin Centru",
                "payment_method_ids": [Command.set(card.ids)],
                "iface_tax_included": "total",
                # Product Info shows Cost and Margin only with this setting (captura 05).
                "is_margins_costs_accessible_to_every_user": True,
            }
        )
        cls.config.open_ui()
        cls.config.current_session_id.set_opening_control(0, "")

    def _pos(self, name, body, highlight):
        return {
            "path": f"/pos/ui/{self.config.id}",
            "name": name,
            "wait": ".open-register-btn, .product-screen",
            "timeout": 60000,
            "eval": "async () => {" + JS_HELPERS + OPEN_REGISTER + body + "}",
            "eval_wait": 500,
            "highlight": highlight,
            "settle": 800,
        }

    def _shots(self):
        coffee_card = f".product-screen article[data-product-id='{self.coffee.id}']"
        add_coffee = f'document.querySelector("{coffee_card}").click();'
        # The backend save of the new price, made while the register stays open (as from another tab).
        save_new_price = f"""
            await fetch('/web/dataset/call_kw/product.template/write', {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{jsonrpc: '2.0', method: 'call', params: {{
                    model: 'product.template', method: 'write',
                    args: [[{self.coffee.id}], {{list_price: {NEW_PRICE}}}], kwargs: {{}},
                }}}}),
            }});
            const tmpl = () => window.posmodel.models['product.template'].get({self.coffee.id});
            await until(() => tmpl().list_price === {NEW_PRICE}, 'PRICE_SYNCHRONISATION');
        """
        # The cost saved on the variant (product.product), not on the template, then the Product Info
        # window of the open register: Cost comes from the template, Total Cost from the order lines'
        # variant, so both pushed records must carry the new cost.
        save_variant_cost = f"""
            await fetch('/web/dataset/call_kw/product.product/write', {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{jsonrpc: '2.0', method: 'call', params: {{
                    model: 'product.product', method: 'write',
                    args: [[{self.coffee_variant.id}], {{standard_price: {NEW_COST}}}], kwargs: {{}},
                }}}}),
            }});
            const models = window.posmodel.models;
            await until(
                () => models['product.product'].get({self.coffee_variant.id}).standard_price === {NEW_COST}
                    && models['product.template'].get({self.coffee.id}).standard_price === {NEW_COST},
                'PRICE_SYNCHRONISATION variant cost'
            );
            await window.posmodel.onProductInfoClick(models['product.template'].get({self.coffee.id}));
            await wait('.modal-content .section-financials');
            await sleep(800);
        """
        return [
            self._pos(
                "01_pos_pret_vechi.png",
                add_coffee + "await wait('.order-container .orderline'); await sleep(600);",
                [".order-container .orderline"],
            ),
            {
                "url": f"model=product.template&id={self.coffee.id}&view_type=form",
                "name": "02_pret_nou_produs.png",
                "wait": ".o_form_view div[name='list_price'] input",
                "timeout": 60000,
                "eval": f"""async () => {{
                    const input = document.querySelector("div[name='list_price'] input");
                    const ro = (document.documentElement.lang || '').startsWith('ro');
                    input.value = ro ? '{NEW_PRICE}'.replace('.', ',') : '{NEW_PRICE}';
                    input.dispatchEvent(new Event('input', {{bubbles: true}}));
                    input.dispatchEvent(new Event('change', {{bubbles: true}}));
                    await new Promise((r) => setTimeout(r, 600));
                }}""",
                "highlight": ["div:has(> div[name='list_price'])"],
                "settle": 1200,
            },
            self._pos(
                "03_pos_pret_actualizat.png",
                save_new_price
                + add_coffee
                + "await until(() => document.querySelectorAll('.order-container .orderline').length > 1,"
                + " 'second line'); await sleep(600);",
                [".order-container .orderline:last-of-type"],
            ),
            {
                "url": f"model=product.product&id={self.coffee_variant.id}&view_type=form",
                "name": "04_cost_varianta.png",
                "wait": ".o_form_view div[name='standard_price'] input",
                "timeout": 60000,
                "eval": f"""async () => {{
                    const input = document.querySelector("div[name='standard_price'] input");
                    const ro = (document.documentElement.lang || '').startsWith('ro');
                    input.value = ro ? '{NEW_COST:.2f}'.replace('.', ',') : '{NEW_COST:.2f}';
                    input.dispatchEvent(new Event('input', {{bubbles: true}}));
                    input.dispatchEvent(new Event('change', {{bubbles: true}}));
                    await new Promise((r) => setTimeout(r, 600));
                }}""",
                "highlight": ["div:has(> div[name='standard_price'])"],
                "settle": 1200,
            },
            self._pos(
                "05_pos_info_cost.png",
                save_variant_cost,
                [".modal-content .section-financials", ".modal-content .section-order"],
            ),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 720), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 720), hide_systray=True, lang="en_US")
