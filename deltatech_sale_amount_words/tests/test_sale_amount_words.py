# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from lxml import html

from odoo import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestSaleAmountWords(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Words Customer", "lang": "en_US"})
        cls.product = cls.env["product.product"].create({"name": "Oak table", "list_price": 121.5, "taxes_id": False})
        cls.order = cls.env["sale.order"].create(
            {"partner_id": cls.partner.id, "order_line": [Command.create({"product_id": cls.product.id})]}
        )
        cls.order.order_line.write({"price_unit": 1121.5, "tax_ids": [Command.clear()]})
        cls.order.currency_id.write({"currency_unit_label": "Coins", "currency_subunit_label": "Pennies"})
        cls.words = "One Thousand One Hundred And Twenty-One Coins and Fifty Pennies"

    def _words(self, content):
        return [
            " ".join(block.text_content().split())
            for block in html.fromstring(content).xpath("//div[@name='amount_words']")
        ]

    def _report(self, report="sale.report_saleorder"):
        return self._words(self.env["ir.actions.report"]._render_qweb_html(report, self.order.ids)[0])

    def test_quotation_order_and_pro_forma(self):
        expected = [f"Total amount in words: {self.words}"]
        self.assertEqual(self._report(), expected)
        self.assertEqual(self._report("sale.report_saleorder_pro_forma"), expected)
        self.order.action_confirm()
        self.assertEqual(self._report(), expected)

    def test_portal(self):
        self.order.action_confirm()
        self.assertEqual(self._words(self.url_open(self.order.get_portal_url()).content), self._report())
        self.order.company_id.x_hide_sale_amount_words = True
        self.assertEqual(self._words(self.url_open(self.order.get_portal_url()).content), [])

    def test_language_of_the_customer(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        self.partner.lang = "fr_FR"
        self.assertIn("Mille Cent Vingt Et Un", self._report()[0])

    def test_option(self):
        """The option of the settings is written on the company and hides the amount."""
        self.env["res.config.settings"].create({"x_hide_sale_amount_words": True}).execute()
        self.assertTrue(self.env.company.x_hide_sale_amount_words)
        self.assertEqual(self._report(), [])
