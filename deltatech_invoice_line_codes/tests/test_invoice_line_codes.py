# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from lxml import html

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestInvoiceLineCodes(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_a.write({"default_code": "REF-A", "barcode": "5941234567899"})
        cls.product_b.write({"default_code": False, "barcode": False})
        cls.invoice = cls._create_move("out_invoice")

    @classmethod
    def _create_move(cls, move_type):
        return cls.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": cls.partner_a.id,
                "invoice_date": "2026-12-01",
                "invoice_line_ids": [
                    Command.create({"display_type": "line_section", "name": "Section"}),
                    Command.create({"product_id": cls.product_a.id, "name": "Oak table", "price_unit": 100}),
                    Command.create({"product_id": cls.product_b.id, "price_unit": 50}),
                    Command.create({"name": "Without product", "price_unit": 10}),
                ],
            }
        )

    def _codes(self, move=None, reference_in_label=False):
        """The text of the codes block, for each line that has one."""
        move = move or self.invoice
        report = self.env["ir.actions.report"].with_context(display_default_code=reference_in_label)
        content, _type = report._render_qweb_html("account.account_invoices", move.ids)
        blocks = html.fromstring(content).xpath(
            "//td[@name='account_invoice_line_name']//*[@name='invoice_line_codes']"
        )
        return [" ".join(block.text_content().split()) for block in blocks]

    def _skip_without(self, field):
        if field not in self.env["product.product"]._fields:
            self.skipTest(f"{field} is not installed")

    def test_reference_and_barcode(self):
        self.assertEqual(self._codes(), ["Ref.: REF-A Barcode: 5941234567899"])

    def test_other_documents(self):
        for move_type in ("out_refund", "in_invoice"):
            with self.subTest(move_type=move_type):
                move = self._create_move(move_type)
                self.assertEqual(self._codes(move), ["Ref.: REF-A Barcode: 5941234567899"])

    def test_reference_not_repeated(self):
        """By default, the label of the line starts with [REF-A]."""
        self.assertEqual(self._codes(reference_in_label=True), ["Barcode: 5941234567899"])

    def test_options(self):
        company = self.invoice.company_id
        company.x_hide_invoice_reference = True
        self.assertEqual(self._codes(), ["Barcode: 5941234567899"])
        company.write({"x_hide_invoice_reference": False, "x_hide_invoice_barcode": True})
        self.assertEqual(self._codes(), ["Ref.: REF-A"])
        company.x_hide_invoice_reference = True
        self.assertEqual(self._codes(), [])

    def test_hs_code_and_origin(self):
        self._skip_without("country_of_origin")
        self.product_b.write({"hs_code": "9403.60", "country_of_origin": self.env.ref("base.ro").id})
        self.assertEqual(self._codes()[1], "HS Code: 9403.60 Origin: Romania")
        self.invoice.company_id.x_hide_invoice_hs_code = True
        self.assertEqual(self._codes()[1], "Origin: Romania")
        self.invoice.company_id.x_hide_invoice_origin = True
        self.assertEqual(len(self._codes()), 1)

    def test_origin_in_the_language_of_the_customer(self):
        self._skip_without("country_of_origin")
        self.env["res.lang"]._activate_lang("fr_FR")
        country = self.env.ref("base.de")
        country.with_context(lang="fr_FR").name = "Allemagne"
        self.product_b.country_of_origin = country
        self.partner_a.lang = "fr_FR"
        self.assertIn("Allemagne", self._codes()[1])

    def test_intrastat(self):
        self._skip_without("intrastat_code_id")
        code = (
            self.env["account.intrastat.code"]
            .sudo()
            .create({"name": "Tables", "code": "94036010", "type": "commodity"})
        )
        self.product_b.write({"intrastat_code_id": code.id, "intrastat_origin_country_id": self.env.ref("base.ro").id})
        self.assertEqual(self._codes()[1], "HS Code: 94036010 Origin: Romania")

    def test_setting(self):
        """The options of the settings are written on the company."""
        names = [
            "x_hide_invoice_reference",
            "x_hide_invoice_barcode",
            "x_hide_invoice_hs_code",
            "x_hide_invoice_origin",
        ]
        self.env["res.config.settings"].create(dict.fromkeys(names, True)).execute()
        for name in names:
            self.assertTrue(self.env.company[name], name)
