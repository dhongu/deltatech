# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools.safe_eval import safe_eval


class TestProductList(TransactionCase):
    def setUp(self):
        super().setUp()
        self.company = self.env.ref("base.main_company")
        self.product_list = self.env["product.list"].create(
            {
                "name": "Test Product List",
                "products_domain": str([["sale_ok", "=", True]]),
                "active": True,
                "limit": 80,
                "company_id": self.company.id,
            }
        )

    def test_product_list_creation(self):
        self.assertEqual(self.product_list.name, "Test Product List")
        self.assertEqual(safe_eval(self.product_list.products_domain), [["sale_ok", "=", True]])
        self.assertTrue(self.product_list.active)
        self.assertEqual(self.product_list.limit, 80)
        self.assertEqual(self.product_list.company_id, self.company)

    def test_json_domain_is_rejected(self):
        """JSON booleans (``true``) cannot be read by safe_eval: the domain is refused."""
        with self.assertRaises(ValidationError):
            self.product_list.products_domain = '[["sale_ok", "=", true]]'

    def test_default_domain_is_valid(self):
        product_list = self.env["product.list"].create({"name": "Default"})
        self.assertEqual(safe_eval(product_list.products_domain), [["sale_ok", "=", True]])
