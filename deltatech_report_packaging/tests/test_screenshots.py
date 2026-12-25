# © 2026 Deltatech
# See README.rst file on addons root folder for license details
"""Capturi de ecran pentru fișa consultant (RO) și USAGE.md (EN), cu date demo.

Rulare, pe o bază nouă:

    ./odoo/odoo-bin -c odoo.conf -d <db> --without-demo \
        -i l10n_ro,deltatech_report_packaging,deltatech_doc_screenshots \
        --test-tags=/deltatech_report_packaging:TestReportPackagingScreenshots --stop-after-init
"""

import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

TAB = {"ro_RO": "Materiale de ambalaj", "en_US": "Packaging materials"}

# selectează toate facturile din listă, deschide raportul din meniul de acțiuni și îl calculează
RUN_REPORT = """async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const click = async (find) => {
        for (let i = 0; i < 40; i++) {
            const el = find();
            if (el) {
                el.click();
                await wait(600);
                return;
            }
            await wait(200);
        }
        throw new Error("element not found: " + find);
    };
    const labels = ["Raport materiale de ambalaj", "Packaging materials report"];
    await click(() => document.querySelector("thead .o_list_record_selector input"));
    await click(() =>
        [...document.querySelectorAll(".o_cp_action_menus .dropdown-toggle")].find((el) =>
            ["Acțiuni", "Actions"].includes(el.textContent.trim())
        )
    );
    await click(() =>
        [...document.querySelectorAll(".o-dropdown--menu .o-dropdown-item, .o-dropdown--menu .dropdown-item")].find(
            (el) => labels.includes(el.textContent.trim())
        )
    );
    await click(() => document.querySelector(".modal button[name='do_report']"));
    await wait(1500);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestReportPackagingScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_report_packaging"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Comerț SRL")
        company = cls.env.company
        admin = cls.env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [Command.link(cls.env.ref("product.group_product_manager").id)]
        cls.env = cls.env(user=admin, context=dict(cls.env.context, lang="ro_RO", allowed_company_ids=company.ids))
        env = cls.env

        def materials(*rows):
            return [
                Command.create({"material_type": kind, "qty_purchase": purchase, "qty_sale": sale})
                for kind, purchase, sale in rows
            ]

        # cantități în kg pe unitatea produsului
        cls.category = env["product.category"].create(
            {"name": "Băuturi", "packaging_material_ids": materials(("pet", 0.04, 0.04), ("paper", 0.0, 0.02))}
        )
        cls.water = env["product.product"].create(
            {"name": "Apă minerală 2 L", "categ_id": cls.category.id, "type": "consu", "list_price": 4.0}
        )
        cls.vase = env["product.product"].create(
            {
                "name": "Vază ceramică",
                "categ_id": env["product.category"].create({"name": "Decorațiuni"}).id,
                "type": "consu",
                "list_price": 85.0,
                "packaging_material_ids": materials(("paper", 0.2, 0.5), ("plastic", 0.1, 0.0)),
            }
        )
        partner = env["res.partner"].create({"name": "Magazin Exemplu SRL", "country_id": env.ref("base.ro").id})
        vendor = env["res.partner"].create({"name": "Atelier Ceramică SRL", "country_id": env.ref("base.ro").id})
        unit = env.ref("uom.product_uom_unit")
        pack = env.ref("uom.product_uom_pack_6")

        def invoice(move_type, contact, lines, **vals):
            move = env["account.move"].create(
                {
                    "move_type": move_type,
                    "partner_id": contact.id,
                    "invoice_date": "2026-11-10",
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "product_id": product.id,
                                "quantity": quantity,
                                "product_uom_id": uom.id,
                                "price_unit": price,
                            }
                        )
                        for product, quantity, uom, price in lines
                    ],
                    **vals,
                }
            )
            move.action_post()
            return move

        cls.invoice = invoice("out_invoice", partner, [(cls.water, 100, unit, 4.0), (cls.vase, 10, unit, 85.0)])
        invoice("out_invoice", partner, [(cls.water, 10, pack, 22.0)])
        cls.bill = invoice("in_invoice", vendor, [(cls.vase, 50, unit, 40.0)], ref="AC-1024")
        env.flush_all()

    def _url(self, action, **params):
        menu = self.env.ref("account.menu_finance")
        extra = "".join(f"&{key}={value}" for key, value in params.items())
        return f"action={self.env.ref(action).id}&menu_id={menu.id}{extra}"

    def _form(self, action, record):
        return self._url(action, id=record.id, model=record._name, view_type="form")

    def _shots(self):
        invoice_shot = {
            "wait": ".o_form_view",
            "click_tab": TAB,
            "highlight": ["button[name='refresh_packaging_material']", "div[name='packaging_material_ids']"],
            "settle": 1500,
        }
        return [
            {
                "url": self._form("product.product_category_action_form", self.category),
                "name": "01_categorie_materiale.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='packaging_material_ids']"],
                "settle": 1500,
            },
            {
                "url": self._form("account.product_product_action_sellable", self.vase.product_tmpl_id),
                "name": "02_produs_materiale.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Inventar", "en_US": "Inventory"},
                "highlight": ["div[name='packaging_material_ids']"],
                "settle": 1500,
            },
            {
                "url": self._form("account.action_move_out_invoice", self.invoice),
                "name": "03_factura_client.png",
                **invoice_shot,
            },
            {
                "url": self._form("account.action_move_in_invoice", self.bill),
                "name": "04_factura_furnizor.png",
                **invoice_shot,
            },
            {
                "url": self._url("account.action_move_out_invoice", view_type="list"),
                "name": "05_raport.png",
                "wait": ".o_list_view",
                "eval": RUN_REPORT,
                "eval_wait": 1000,
                "settle": 1500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
