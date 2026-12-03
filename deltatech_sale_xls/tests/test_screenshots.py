# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Export și import linii de comandă în Excel" (RO) și
# pentru readme/USAGE.md (EN), plus GIF-ul demo al paginii Apps (EN).
#
# Seedează două comenzi: una cu produse comandate (înainte de import) și una în care un fișier
# Excel a actualizat cantitățile și prețurile, cu produs dublat și rânduri sărite.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_sale_xls,l10n_ro_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import json
import unittest

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Deschide din meniul de acțiuni al listei ecranul „Import records".
JS_OPEN_BODY = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const findItem = () => [...document.querySelectorAll('.o-dropdown-item')]
        .find((i) => /Import/i.test(i.textContent));
    await sleep(1500);
    for (let attempt = 0; attempt < 6 && !findItem(); attempt++) {
        const cog = document.querySelector('.o_control_panel .o_cp_action_menus .fa-cog')
            || document.querySelector('.o_control_panel .fa-cog');
        if (cog) (cog.closest('button') || cog).click();
        await sleep(1200);
    }
    const item = findItem();
    if (item) item.click();
    await sleep(2500);
"""

# Încarcă un CSV cu un produs absent de pe comandă și unul inexistent, apoi apasă Test.
JS_UPLOAD_BODY = """
    const csv = "\\ufeff" + HEADER + "\\n[HAR-A4] Hârtie copiator A4,20,24.0\\n[CAP-01] Capsator,5,18.0\\n[XXX] Produs inexistent,1,1.0\\n";
    const input = document.querySelector("input[type=file]");
    const dt = new DataTransfer();
    dt.items.add(new File([csv], "comanda_client.csv", {type: "text/csv"}));
    input.files = dt.files;
    input.dispatchEvent(new Event("change", {bubbles: true}));
    await sleep(4000);
    const test = [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "Test");
    if (test) test.click();
    await sleep(4000);
"""
JS_OPEN_IMPORT = "async () => {" + JS_OPEN_BODY + "}"
HEADERS = {"ro_RO": "Produs,Cantitate,Preț unitar", "en_US": "Product,Quantity,Unit Price"}
JS_UPLOAD_AND_TEST = {
    lang: "async () => {" + JS_OPEN_BODY + JS_UPLOAD_BODY.replace("HEADER", json.dumps(header)) + "}"
    for lang, header in HEADERS.items()
}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleXlsScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_sale_xls"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Comerț SRL")
        env = cls.env(context=dict(cls.env.context, tracking_disable=True), su=True)
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [(4, company.id)], "company_id": company.id, "name": "Maria Ionescu"})
        client = env["res.partner"].create({"name": "Alfa Distribuție SRL", "is_company": True})
        product = env["product.product"]
        cls.hartie = product.create({"name": "Hârtie copiator A4", "default_code": "HAR-A4", "list_price": 25.0})
        cls.dosar = product.create({"name": "Dosar plastic", "default_code": "DOS-PL", "list_price": 3.5})
        cls.pix = product.create({"name": "Pix albastru", "default_code": "PIX-AL", "list_price": 1.2})
        cls.capsator = product.create({"name": "Capsator", "default_code": "CAP-01", "list_price": 18.0})

        def make_order(lines):
            return env["sale.order"].create(
                {
                    "partner_id": client.id,
                    "company_id": company.id,
                    "order_line": [
                        (0, 0, {"product_id": p.id, "product_uom_qty": qty, "price_unit": price})
                        for p, qty, price in lines
                    ],
                }
            )

        # Comanda înainte de import
        cls.order_before = make_order([(cls.hartie, 10, 25.0), (cls.dosar, 50, 3.5), (cls.pix, 100, 1.2)])
        # Comanda după import: cantitățile din fișier, produs dublat în fișier și rânduri sărite
        cls.order_after = make_order([(cls.hartie, 10, 25.0), (cls.dosar, 50, 3.5), (cls.pix, 100, 1.2)])
        fields = ["product_id", "product_uom_qty", "price_unit"]
        data = [
            ["[HAR-A4] Hârtie copiator A4", "20", "24.0"],
            ["[DOS-PL] Dosar plastic", "80", "3.2"],
            ["[DOS-PL] Dosar plastic", "90", "3.0"],
            ["[CAP-01] Capsator", "5", "18.0"],
            ["[XXX] Produs inexistent", "1", "1.0"],
        ]
        env["sale.order.line"].with_context(default_order_id=cls.order_after.id).load(fields, data)
        env.cr.flush()

    def _shots(self):
        order = self.order_before
        form = {"id": order.id, "model": "sale.order", "view_type": "form"}
        form_url = "&".join(f"{k}={v}" for k, v in form.items())
        return [
            {
                "url": form_url,
                "name": "01_comanda_buton.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='show_order_lines']"],
                "hide_chatter": True,
            },
            {
                "url": form_url,
                "name": "02_linii_comanda.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='show_order_lines']",
                "wait_after": ".o_list_view",
                "settle": 2000,
            },
            {
                "url": form_url,
                "name": "03_import.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='show_order_lines']",
                "wait_after": ".o_list_view",
                "eval": JS_OPEN_IMPORT,
                "settle": 2000,
            },
            {
                "url": form_url,
                "name": "04_avertismente_import.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='show_order_lines']",
                "wait_after": ".o_list_view",
                "eval": JS_UPLOAD_AND_TEST,
                "eval_wait": 1500,
                "settle": 2000,
            },
            {
                "url": f"id={self.order_after.id}&model=sale.order&view_type=form",
                "name": "05_comanda_dupa_import.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='show_order_lines']",
                "wait_after": ".o_list_view",
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        before = f"id={self.order_before.id}&model=sale.order&view_type=form"
        after = f"id={self.order_after.id}&model=sale.order&view_type=form"
        upload = "async () => {const sleep = (ms) => new Promise((r) => setTimeout(r, ms));" + (
            JS_UPLOAD_BODY.replace("HEADER", json.dumps(HEADERS["en_US"])) + "}"
        )
        return [
            {"goto": before, "wait": ".o_form_view"},
            {"caption": "A customer sends order changes as a spreadsheet", "hold": 3000},
            {
                "caption": "The salesperson opens the order lines",
                "move": "button[name='show_order_lines']",
                "hold": 800,
            },
            {"click": "button[name='show_order_lines']", "wait_after": ".o_list_view", "hold": 2500},
            {"caption": "The same list loads the customer's file back", "eval": JS_OPEN_IMPORT, "hold": 3000},
            {"caption": "Each row is matched to a line by product", "eval": upload, "hold": 4000},
            {"caption": "Rows that cannot be loaded come up as warnings", "hold": 3500},
            {
                "goto": after,
                "wait": ".o_form_view",
                "caption": "Back on the order, nothing was typed by hand",
                "hold": 2500,
            },
            {"click": "button[name='show_order_lines']", "wait_after": ".o_list_view", "hold": 500},
            {"caption": "Quantities and prices now follow the file", "hold": 4500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
