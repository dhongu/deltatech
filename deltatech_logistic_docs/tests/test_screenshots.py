# © 2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Documente logistice și Facturi Originale" — generate în timpul
# testelor, pe compania „Demo Achiziții SRL": în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md.
#
# Seed: o comandă de achiziție recepționată și facturată. Factura PDF a furnizorului a ajuns
# pe comandă (nu pe factură), pe recepție e un CMR, iar pe factură doar XML-ul e-Factura,
# deci factura nu are atașament principal: Facturi Originale tipărește PDF-ul de pe comandă.
#
# Rulare:
#   odoo-bin -c odoo.conf -d <db> -i deltatech_logistic_docs,deltatech_doc_screenshots,l10n_ro \
#       --test-tags=/deltatech_logistic_docs:TestLogisticDocsScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import base64
import io
import os
import shutil
import subprocess
import tempfile
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

DOCS_BUTTON = "button[name='attachment_tree_view']"

# meniul ⋮ al formularului, apoi submeniul de tipărire (în Odoo 20 rapoartele PDF stau acolo)
OPEN_PRINT_MENU = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector(".o_cp_action_menus button:has([data-icon='more_vert'])").click();
    for (let t = 0; t < 10000; t += 200) {
        const sub = [...document.querySelectorAll(".o-dropdown--menu button")]
            .find((b) => b.querySelector("[data-icon='print']"));
        if (sub) { sub.click(); break; }
        await sleep(200);
    }
    await sleep(800);
}"""


def _supplier_invoice_pdf():
    """PDF-ul facturii trimise de furnizor (date de exemplu)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    stream = io.BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    width, height = A4
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(60, height - 150, "FACTURA FISCALA  seria FZ nr. 1043")
    pdf.setFont("Helvetica", 12)
    lines = [
        "Furnizor: Ambalaje Carpati SRL, CUI RO12345678",
        "Cumparator: Demo Achizitii SRL, CUI RO14388698",
        "",
        "Cutie carton 40x30x20          200 buc x 4,50 = 900,00 RON",
        "TVA 21%                                         189,00 RON",
        "Total de plata                                1.089,00 RON",
    ]
    for i, line in enumerate(lines):
        pdf.drawString(60, height - 200 - 20 * i, line)
    pdf.showPage()
    pdf.save()
    return stream.getvalue()


def _cmr_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    stream = io.BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(60, A4[1] - 150, "CMR  nr. 55871")
    pdf.showPage()
    pdf.save()
    return stream.getvalue()


@tagged("-at_install", "post_install", "fise_screenshots")
class TestLogisticDocsScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_logistic_docs"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Achiziții SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("purchase.group_purchase_manager", "stock.group_stock_manager"):
            group = env.ref(xmlid)
            env.user.group_ids = [Command.link(group.id)]
            admin.group_ids = [Command.link(group.id)]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "WH"})
        warehouse.in_type_id.name = "Recepții"

        cls.vendor = env["res.partner"].create(
            {"name": "Ambalaje Carpați SRL", "is_company": True, "country_id": env.ref("base.ro").id}
        )
        product = env["product.product"].create(
            {"name": "Cutie carton 40x30x20", "is_storable": True, "standard_price": 4.5}
        )
        cls.purchase = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "partner_ref": "FZ 1043",
                "order_line": [Command.create({"product_id": product.id, "product_qty": 200, "price_unit": 4.5})],
            }
        )
        cls.purchase.name = "P00001"  # numele fix, ca textele capturilor din fișă să rămână valabile
        cls.purchase.button_confirm()
        cls.receipt = cls.purchase.picking_ids
        for move in cls.receipt.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        cls.receipt.button_validate()
        cls.purchase.action_create_invoice()
        cls.bill = cls.purchase.invoice_ids
        cls.bill.write({"invoice_date": cls.bill.date, "ref": "FZ 1043"})
        cls.bill.action_post()

        Attachment = env["ir.attachment"]
        Attachment.create(
            {
                "name": "Factura_FZ1043.pdf",
                "raw": _supplier_invoice_pdf(),
                "mimetype": "application/pdf",
                "res_model": "purchase.order",
                "res_id": cls.purchase.id,
            }
        )
        Attachment.create(
            {
                "name": "CMR_55871.pdf",
                "raw": _cmr_pdf(),
                "mimetype": "application/pdf",
                "res_model": "stock.picking",
                "res_id": cls.receipt.id,
            }
        )
        Attachment.create(
            {
                "name": "eFactura_FZ1043.xml",
                "raw": b"<?xml version='1.0'?><Invoice/>",
                "mimetype": "application/xml",
                "res_model": "account.move",
                "res_id": cls.bill.id,
            }
        )
        cls.bill.message_main_attachment_id = False
        env.flush_all()

    def _form(self, record, name, **extra):
        shot = {
            "url": f"id={record.id}&model={record._name}&view_type=form",
            "name": name,
            "wait": ".o_form_view",
            "settle": 2000,
        }
        shot.update(extra)
        return shot

    def _original_bills_shot(self, name):
        """Prima pagină a PDF-ului Facturi Originale, ca imagine (cere pdftoppm)."""
        if not shutil.which("pdftoppm"):
            return None
        content, _type = (
            self.env["ir.actions.report"]
            .with_context(force_report_rendering=True)
            ._render_qweb_pdf("account.report_original_vendor_bill", res_ids=self.bill.ids)
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "original.pdf")
            with open(src, "wb") as f:
                f.write(content)
            subprocess.run(
                ["pdftoppm", "-png", "-r", "90", "-f", "1", "-l", "1", src, os.path.join(tmp, "p")], check=True
            )
            png = next(p for p in os.listdir(tmp) if p.endswith(".png"))
            with open(os.path.join(tmp, png), "rb") as f:
                data = base64.b64encode(f.read()).decode()
        html = (
            "<html><body style='margin:0;padding:24px;background:#f2f2f2'>"
            f"<img src='data:image/png;base64,{data}' "
            "style='display:block;margin:auto;box-shadow:0 0 8px #999;background:#fff'/>"
            "</body></html>"
        )
        return {"html": html, "name": name, "full": True}

    def _shots(self):
        shots = [
            self._form(self.purchase, "01_comanda_achizitie_documente.png", highlight=DOCS_BUTTON),
            self._form(self.receipt, "02_receptie_documente.png", highlight=DOCS_BUTTON),
            self._form(self.bill, "03_factura_furnizor_documente.png", highlight=DOCS_BUTTON),
            self._form(
                self.bill,
                "04_documente_din_flux.png",
                click_btn=DOCS_BUTTON,
                wait_after=".o_kanban_view",
                highlight="button[name='button_download']",
            ),
            self._form(
                self.bill,
                "05_meniu_facturi_originale.png",
                eval=OPEN_PRINT_MENU,
                eval_wait=1200,
                highlight={
                    "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Facturi Originale')",
                    "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Original Bills')",
                },
                trim=False,
            ),
        ]
        pdf_shot = self._original_bills_shot("06_facturi_originale_pdf.png")
        if pdf_shot:
            shots.append(pdf_shot)
        return shots

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US", hide_systray=True)
