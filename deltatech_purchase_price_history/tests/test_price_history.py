# ©  2024-now Deltatech
#              Dan Stoica <danila(@)terrabit(.)ro
# See README.rst file on addons root folder for license details

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestPurchasePriceHistory(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_2 = cls.setup_other_company()["company"]
        cls.today = fields.Date.context_today(cls.env["account.move"])
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.product = cls._product("Test A")

    @classmethod
    def _product(cls, name):
        return cls.env["product.product"].create(
            {"name": name, "type": "consu", "purchase_ok": True, "supplier_taxes_id": [Command.clear()]}
        )

    def _bill(self, lines, move_type="in_invoice", date=None, post=True, company=None):
        """lines: list of (product, quantity, price_unit[, uom])"""
        date = date or self.today
        bill = (
            self.env["account.move"]
            .with_company(company or self.env.company)
            .create(
                {
                    "move_type": move_type,
                    "partner_id": self.partner_a.id,
                    "invoice_date": date,
                    "date": date,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "product_id": line[0].id,
                                "quantity": line[1],
                                "price_unit": line[2],
                                "tax_ids": [Command.clear()],
                                **({"product_uom_id": line[3].id} if len(line) > 3 else {}),
                            }
                        )
                        for line in lines
                    ],
                }
            )
        )
        if post:
            bill.action_post()
        return bill

    def _assert_prices(self, template, min_price, max_price, avg_price, company=None):
        template = template.with_company(company or self.env.company)
        self.assertAlmostEqual(template.min_purchase_price, min_price)
        self.assertAlmostEqual(template.max_purchase_price, max_price)
        self.assertAlmostEqual(template.avg_purchase_price, avg_price)

    def _compute(self):
        self.env["product.template"].compute_purchase_history()

    def test_product_purchase_prices(self):
        self._bill([(self.product, 1, 10.0)])
        self._bill([(self.product, 1, 20.0)])
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 10.0, 20.0, 15.0)

    def test_excluded_bills(self):
        self._bill([(self.product, 1, 10.0)])
        self._bill([(self.product, 1, 20.0)])
        # older than 12 months, draft bill, vendor credit note: not taken into account
        self._bill([(self.product, 1, 5.0)], date=self.today - relativedelta(months=13))
        self._bill([(self.product, 1, 1.0)], post=False)
        self._bill([(self.product, 1, 2.0)], move_type="in_refund")
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 10.0, 20.0, 15.0)

    def test_zero_price_lines_excluded(self):
        free_product = self._product("Free")
        self._bill([(self.product, 1, 10.0), (self.product, 1, 0.0), (self.product, 1, -3.0)])
        self._bill([(free_product, 1, 0.0)])
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 10.0, 10.0, 10.0)
        self._assert_prices(free_product.product_tmpl_id, 0.0, 0.0, 0.0)

    def test_uom_conversion(self):
        # 1 dozen at 120 = 10 per unit (the product unit of measure)
        self._bill([(self.product, 1, 120.0, self.uom_dozen)])
        self._bill([(self.product, 2, 20.0)])
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 10.0, 20.0, 15.0)

    def test_values_reset(self):
        bill = self._bill([(self.product, 1, 10.0)])
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 10.0, 10.0, 10.0)
        # the product has no more bills in the last 12 months: the old values are cleared
        bill.button_draft()
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 0.0, 0.0, 0.0)

    def test_multi_company(self):
        self._bill([(self.product, 1, 10.0)])
        self._bill([(self.product, 1, 100.0)], company=self.company_2)
        self._bill([(self.product, 1, 200.0)], company=self.company_2)
        self._compute()
        self._assert_prices(self.product.product_tmpl_id, 10.0, 10.0, 10.0)
        self._assert_prices(self.product.product_tmpl_id, 100.0, 200.0, 150.0, company=self.company_2)
