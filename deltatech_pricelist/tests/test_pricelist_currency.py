# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from ..hooks import post_init_hook


@tagged("post_install", "-at_install")
class TestPricelistCurrency(TransactionCase):
    def test_new_company_price_currency_is_company_currency(self):
        ron = self.env.ref("base.RON")
        company = self.env["res.company"].create({"name": "RON Company", "currency_id": ron.id})
        self.assertEqual(company.price_currency_id, ron)
        template = self.env["product.template"].with_company(company).create({"name": "P", "company_id": company.id})
        self.assertEqual(template.currency_id, ron)

    def test_explicit_price_currency_kept(self):
        ron = self.env.ref("base.RON")
        eur = self.env.ref("base.EUR")
        company = self.env["res.company"].create(
            {"name": "EUR price Company", "currency_id": ron.id, "price_currency_id": eur.id}
        )
        self.assertEqual(company.price_currency_id, eur)

    def test_fallback_to_company_currency(self):
        ron = self.env.ref("base.RON")
        company = self.env["res.company"].create({"name": "No price cur", "currency_id": ron.id})
        company.price_currency_id = False
        template = self.env["product.template"].create({"name": "Q", "company_id": company.id})
        self.assertEqual(template.currency_id, ron)

    def test_post_init_hook_fills_missing_currency(self):
        ron = self.env.ref("base.RON")
        company = self.env["res.company"].create({"name": "Hook company", "currency_id": ron.id})
        company.price_currency_id = False
        post_init_hook(self.env)
        self.assertEqual(company.price_currency_id, ron)
