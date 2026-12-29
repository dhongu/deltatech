# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestVendorCostOverhead(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.component = cls.env["product.product"].create({"name": "Board", "standard_price": 5.0})
        cls.product = cls.env["product.product"].create({"name": "Table"})
        cls.bom = cls._bom(cls.product, cls.component)

    @classmethod
    def _bom(cls, product, component, **vals):
        return cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": product.product_tmpl_id.id,
                "product_qty": 10,
                "bom_line_ids": [Command.create({"product_id": component.id, "product_qty": 10})],
                "overhead_amount": 100,
                "duration": 2,
                "utility_consumption": 3,
                "net_salary_rate": 20,
                "salary_contributions": 7,
                **vals,
            }
        )

    def test_overhead(self):
        wizard = self.env["mrp.bom.vendor.cost"].create({"bom_id": self.bom.id, "quantity": 20})
        # 20 boards, the fixed overhead and 4 hours
        self.assertAlmostEqual(wizard.total_cost, 100 + 100 + 4 * 3 + 4 * 27)
        # the same costs as on the manufacturing order
        production = self.env["mrp.production"].create(
            {"product_id": self.product.id, "bom_id": self.bom.id, "product_qty": 20}
        )
        hours = production.duration_cost
        rates = production.utility_consumption + production.net_salary_rate + production.salary_contributions
        self.assertAlmostEqual(wizard.total_cost - 100, production.overhead_amount + hours * rates)
        wizard.include_overhead = False
        self.assertAlmostEqual(wizard.total_cost, 100)

    def test_kit(self):
        kit = self.env["product.product"].create({"name": "Legs"})
        self._bom(kit, self.component, type="phantom")
        self.bom.bom_line_ids.product_id = kit
        wizard = self.env["mrp.bom.vendor.cost"].create({"bom_id": self.bom.id, "quantity": 10})
        self.assertAlmostEqual(wizard.total_cost, 50 + 100 + 2 * 3 + 2 * 27)
