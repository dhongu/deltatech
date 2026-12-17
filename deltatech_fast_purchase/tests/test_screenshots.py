# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Achiziție rapidă: confirmare, recepție și factură dintr-un clic” —
# generate în timpul testelor, pe compania „Demo Achiziții SRL” în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md.
#
# Seedează: o cerere de ofertă trimisă (butonul „Confirmă, Recepție și Factură” și dialogul lui de
# confirmare), o comandă procesată deja prin buton (recepția validată și factura ciornă), o comandă
# confirmată nerecepționată (butoanele „Recepție și Factură” și „Recepție Aviz”).
#
# Rulare:
#   /opt/odoo-venv/bin/python /opt/odoo/odoo-bin -c /etc/odoo19.conf -d <db> \
#       -i deltatech_fast_purchase,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_fast_purchase:TestFastPurchaseScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Confirmă dialogul „Sigur doriți…” deschis de butonul din antet și așteaptă răspunsul serverului.
CONFIRM_DIALOG = """
    new Promise((resolve) => {
        const wait = (ms) => new Promise((r) => setTimeout(r, ms));
        (async () => {
            try {
                const ok = document.querySelector(".modal-footer .btn-primary");
                if (ok) {
                    ok.click();
                }
                await wait(3000);
            } finally {
                resolve();
            }
        })();
    })
"""

CONFIRM_BUTTON = "button[name='action_button_confirm_to_invoice']"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestFastPurchaseScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_fast_purchase"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Achiziții SRL")
        company = cls.env.company
        cls.env.ref("base.user_admin").write({"company_ids": [Command.link(company.id)], "company_id": company.id})

        env = cls.env
        # depozitul companiei de test se numește „company_1_data”; îi dăm un nume de manual
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DEP"})
        warehouse.in_type_id.name = "Recepții"
        cls.vendor = env["res.partner"].create(
            {"name": "Furnizor Birotică SRL", "country_id": env.ref("base.ro").id, "is_company": True}
        )
        cls.product = env["product.product"].create(
            {
                "name": "Hârtie copiator A4",
                "type": "consu",
                "is_storable": True,
                "standard_price": 22.5,
                "purchase_method": "purchase",
            }
        )

        def make_order(partner_ref):
            return env["purchase.order"].create(
                {
                    "partner_id": cls.vendor.id,
                    "partner_ref": partner_ref,
                    "order_line": [
                        Command.create({"product_id": cls.product.id, "product_qty": 10, "price_unit": 22.5})
                    ],
                }
            )

        # 1. cererea de ofertă trimisă furnizorului: butonul și dialogul de confirmare
        cls.rfq_sent = make_order("FB-2026-0117")
        cls.rfq_sent.write({"state": "sent"})

        # 2. comandă trecută deja prin buton: recepția validată și factura ciornă
        cls.done_order = make_order("FB-2026-0118")
        cls.done_order.write({"state": "sent"})
        action = cls.done_order.action_button_confirm_to_invoice()
        cls.bill = env["account.move"].browse(action["res_id"])
        cls.receipt = cls.done_order.picking_ids

        # 3. comandă confirmată, nerecepționată: „Recepție și Factură” și „Recepție Aviz”
        cls.confirmed_order = make_order("FB-2026-0119")
        cls.confirmed_order.button_confirm()

    def _shots(self):
        return [
            # 1. Cererea de ofertă trimisă, cu butonul „Confirmă, Recepție și Factură”
            {
                "url": f"id={self.rfq_sent.id}&model=purchase.order&view_type=form",
                "name": "01_cerere_oferta_trimisa.png",
                "wait": ".o_form_view",
                "highlight": [CONFIRM_BUTTON, "div[name='partner_ref']"],
                "settle": 2000,
            },
            # 2. Dialogul de confirmare deschis de buton
            {
                "url": f"id={self.rfq_sent.id}&model=purchase.order&view_type=form",
                "name": "02_dialog_confirmare.png",
                "wait": ".o_form_view",
                "click_btn": CONFIRM_BUTTON,
                "wait_after": ".modal-footer .btn-primary",
                "highlight": [".modal-footer .btn-primary"],
                "settle": 1500,
            },
            # 3. Factura furnizorului creată și deschisă de buton, în ciornă
            {
                "url": f"id={self.bill.id}&model=account.move&view_type=form",
                "name": "03_factura_ciorna.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='invoice_line_ids']"],
                "settle": 2500,
                "full": True,
            },
            # 4. Comanda după procesare: confirmată, cu recepția și factura legate
            {
                "url": f"id={self.done_order.id}&model=purchase.order&view_type=form",
                "name": "04_comanda_receptionata_facturata.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_view_picking']", "button[name='action_view_invoice']"],
                "settle": 2000,
            },
            # 5. Recepția validată automat, cu butonul „Factură”
            {
                "url": f"id={self.receipt.id}&model=stock.picking&view_type=form",
                "name": "05_receptie_validata.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_view_invoice']", "div[name='origin']"],
                "settle": 2000,
            },
            # 6. Comanda confirmată: butoanele „Recepție și Factură” și „Recepție Aviz”
            {
                "url": f"id={self.confirmed_order.id}&model=purchase.order&view_type=form",
                "name": "06_comanda_confirmata.png",
                "wait": ".o_form_view",
                "highlight": [CONFIRM_BUTTON, "button[name='action_button_confirm_notice']"],
                "settle": 2000,
            },
            # 7. „Recepție Aviz” deschide recepția comenzii, marcată ca aviz, nevalidată
            {
                "url": f"id={self.confirmed_order.id}&model=purchase.order&view_type=form",
                "name": "07_receptie_aviz.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_button_confirm_notice']",
                "wait_after": ".o_form_view button[name='button_validate']",
                "highlight": ["button[name='button_validate']"],
                "settle": 2000,
            },
            # 8. Comanda deja facturată: butonul se oprește cu „Nu există nimic de facturat”
            {
                "url": f"id={self.done_order.id}&model=purchase.order&view_type=form",
                "name": "08_eroare_nimic_de_facturat.png",
                "wait": ".o_form_view",
                "click_btn": CONFIRM_BUTTON,
                "wait_after": ".modal-footer .btn-primary",
                "eval": CONFIRM_DIALOG,
                "eval_wait": 1500,
                "settle": 1500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
