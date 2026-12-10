# Copyright (C) 2026 Terrabit
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
#
# Capturi de ecran pentru fișa consultant „Sigla echipei de vânzare" — generate în timpul
# testelor, pe „RO Company" în RON: în RO pentru fișă și în EN (static/description/en/) pentru
# readme/USAGE.md.
#
# Seed: compania cu sigla ei, echipa „Casa Verde" cu siglă proprie și echipa „Vânzări directe"
# fără siglă; o comandă a echipei Casa Verde, confirmată, livrată și facturată; o ofertă a
# echipei fără siglă, care tipărește sigla companiei.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_team_logo,deltatech_doc_screenshots \
#       --test-tags=/deltatech_team_logo:TestTeamLogoScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import io
import os
import unittest

from PIL import Image, ImageDraw, ImageFont

from odoo import Command, fields
from odoo.tests import tagged
from odoo.tools import BinaryBytes

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _logo(text, background, foreground="#FFFFFF"):
    """O siglă PNG lizibilă (dreptunghi colorat cu text), ca să se vadă clar pe rapoarte."""
    image = Image.new("RGB", (520, 160), background)
    draw = ImageDraw.Draw(image)
    if os.path.exists(FONT_PATH):
        font = ImageFont.truetype(FONT_PATH, 54)
    else:
        font = ImageFont.load_default(size=54)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    draw.text(((520 - (right - left)) / 2 - left, (160 - (bottom - top)) / 2 - top), text, fill=foreground, font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return BinaryBytes(buffer.getvalue())


@tagged("-at_install", "post_install", "fise_screenshots")
class TestTeamLogoScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_team_logo"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company()
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager"):
            group = env.ref(xmlid)
            admin.group_ids = [Command.link(group.id)]
            env.user.group_ids = [Command.link(group.id)]
        company.logo = _logo("RO Company", "#4A5568")
        cls.company = company
        # date de manual, nu numele utilizatorului și al depozitului din testele contabile
        env.user.name = "Andrei Popescu"
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DEP"})
        sale_tax = company.account_sale_tax_id
        for lang, tax_name in (("en_US", "VAT 21%"), ("ro_RO", "TVA 21%")):
            sale_tax.with_context(lang=lang).name = tax_name

        team = env["crm.team"]
        cls.team_brand = team.create(
            {"name": "Casa Verde", "company_id": company.id, "logo": _logo("Casa Verde", "#2F855A")}
        )
        cls.team_plain = team.create({"name": "Vânzări directe", "company_id": company.id})

        cls.client = env["res.partner"].create(
            {
                "name": "Grădina Ta SRL",
                "street": "Str. Florilor 7",
                "city": "Cluj-Napoca",
                "zip": "400001",
                "country_id": env.ref("base.ro").id,
                "lang": "ro_RO",
            }
        )
        cls.product = env["product.product"].create(
            {
                "name": "Set mobilier grădină",
                "type": "consu",
                "list_price": 1850.0,
                "company_id": company.id,
                "taxes_id": [Command.set(sale_tax.ids)],
            }
        )

        cls.order = cls._order(cls.team_brand)
        # rapoartele afișează `tax_label` (= `invoice_label` sau `name`): eticheta scurtă, pe limbă
        for lang, tax_name in (("en_US", "VAT 21%"), ("ro_RO", "TVA 21%")):
            cls.order.order_line.tax_ids.with_context(lang=lang).write({"name": tax_name, "invoice_label": tax_name})
        cls.order.action_confirm()
        cls.delivery = cls.order.picking_ids
        cls.delivery.move_ids.write({"quantity": 1.0, "picked": True})
        cls.delivery.button_validate()
        cls.invoice = cls.order._create_invoices()
        cls.invoice.invoice_date = fields.Date.context_today(cls.invoice)
        cls.invoice.action_post()

        cls.quotation = cls._order(cls.team_plain)

    @classmethod
    def _order(cls, team):
        return cls.env["sale.order"].create(
            {
                "partner_id": cls.client.id,
                "team_id": team.id,
                "company_id": cls.company.id,
                "order_line": [Command.create({"product_id": cls.product.id, "product_uom_qty": 1.0})],
            }
        )

    def _form(self, model, rec_id):
        return f"id={rec_id}&model={model}&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._form("crm.team", self.team_brand.id),
                "name": "01_echipa_sigla.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='logo']"],
            },
            {
                "url": self._form("sale.order", self.order.id),
                "name": "02_comanda_echipa.png",
                "wait": ".o_form_view",
                "click_tab": "Other Info",
                "highlight": ["div[name='team_id']"],
                "settle": 2000,
            },
            self.report_shot("sale.report_saleorder", self.order, "03_comanda_pdf.png"),
            self.report_shot("stock.report_deliveryslip", self.delivery, "04_aviz_pdf.png"),
            self.report_shot("account.report_invoice", self.invoice, "05_factura_pdf.png"),
            self.report_shot("sale.report_saleorder", self.quotation, "06_oferta_fara_sigla_pdf.png"),
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.client.lang = "en_US"  # comanda, avizul și factura se tipăresc în limba clientului
        self.capture_screenshots(self._shots(), lang="en_US")
