# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from lxml import html

from odoo import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPurchaseAmountWords(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Words Vendor", "lang": "en_US"})
        cls.product = cls.env["product.product"].create({"name": "Oak table"})
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [
                    Command.create(
                        {"product_id": cls.product.id, "product_qty": 1, "price_unit": 1121.5, "tax_ids": False}
                    )
                ],
            }
        )
        cls.order.currency_id.write({"currency_unit_label": "Coins", "currency_subunit_label": "Pennies"})
        cls.words = "One Thousand One Hundred And Twenty-One Coins and Fifty Pennies"

    def _words(self, content):
        return [
            " ".join(block.text_content().split())
            for block in html.fromstring(content).xpath("//div[@name='amount_words']")
        ]

    def _report(self, report="purchase.report_purchaseorder"):
        return self._words(self.env["ir.actions.report"]._render_qweb_html(report, self.order.ids)[0])

    def test_order_and_request_for_quotation(self):
        self.assertEqual(self._report("purchase.report_purchasequotation"), [])
        self.order.button_confirm()
        self.assertEqual(self._report(), [f"Total amount in words: {self.words}"])

    def test_portal(self):
        self.assertEqual(self._words(self.url_open(self.order.get_portal_url()).content), [])
        self.order.button_confirm()
        self.assertEqual(self._words(self.url_open(self.order.get_portal_url()).content), self._report())
        self.order.company_id.x_hide_purchase_amount_words = True
        self.assertEqual(self._words(self.url_open(self.order.get_portal_url()).content), [])

    def test_language_of_the_vendor(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        self.partner.lang = "fr_FR"
        self.assertIn("Mille Cent Vingt Et Un", self._report()[0])

    def test_option(self):
        """The option of the settings is written on the company and hides the amount."""
        self.env["res.config.settings"].create({"x_hide_purchase_amount_words": True}).execute()
        self.assertTrue(self.env.company.x_hide_purchase_amount_words)
        self.assertEqual(self._report(), [])
