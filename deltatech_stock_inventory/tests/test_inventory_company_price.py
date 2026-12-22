# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestInventoryCompanyPrice(TransactionCase):
    """#4117: pretul liniei de inventar se citeste pe compania inventarului, nu pe cea activa."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ir.config_parameter"].sudo().set_str("stock.use_inventory_price", "True")
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create(
            {"name": "4117 company B", "currency_id": cls.company_a.currency_id.id}
        )
        # compania A activa, B permisa: scenariul din issue
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[cls.company_a.id, cls.company_b.id]))
        # shared products: deltatech_product_category defaults company_id to the current company
        cls.product = cls.env["product.product"].create(
            {"name": "4117 shared product", "is_storable": True, "company_id": False}
        )
        cls.product.with_company(cls.company_a).standard_price = 10.0
        cls.product.with_company(cls.company_b).standard_price = 20.0
        cls.location_b = (
            cls.env["stock.warehouse"].search([("company_id", "=", cls.company_b.id)], limit=1).lot_stock_id
        )
        cls.inventory = cls.env["stock.inventory"].create(
            {
                "name": "4117 inventory B",
                "company_id": cls.company_b.id,
                "location_ids": [Command.set(cls.location_b.ids)],
                "product_ids": [Command.set(cls.product.ids)],
                "exhausted": True,
            }
        )

    def _cost(self, company):
        return self.product.with_company(company).standard_price

    def test_generated_line_uses_inventory_company_cost(self):
        self.assertEqual(self.env.company, self.company_a)
        self.inventory.action_start()
        line = self.inventory.line_ids.filtered(lambda ln: ln.product_id == self.product)
        self.assertEqual(len(line), 1)
        self.assertEqual(line.standard_price, 20.0)
        self.assertEqual(line.sudo().unit_value, 20.0)

        line.product_qty = 3.0
        self.inventory.action_validate()

        self.assertEqual(self.inventory.state, "done")
        self.assertEqual(self._cost(self.company_a), 10.0)
        self.assertEqual(self._cost(self.company_b), 20.0)
        self.assertEqual(sum(self.inventory.move_ids.mapped("value")), 60.0)

    def test_manual_line_uses_inventory_company_cost(self):
        self.inventory.action_start()
        product = self.env["product.product"].create(
            {"name": "4117 manual product", "is_storable": True, "company_id": False}
        )
        product.with_company(self.company_a).standard_price = 10.0
        product.with_company(self.company_b).standard_price = 20.0
        line = self.env["stock.inventory.line"].create(
            {
                "inventory_id": self.inventory.id,
                "product_id": product.id,
                "product_uom_id": product.uom_id.id,
                "location_id": self.location_b.id,
                "product_qty": 1.0,
            }
        )
        self.assertEqual(line.standard_price, 20.0)

        # linie creata din lista de linii (action_open_inventory_lines): inventarul vine doar din context
        line.unlink()
        line_ctx = (
            self.env["stock.inventory.line"]
            .with_context(default_inventory_id=self.inventory.id, default_company_id=self.company_b.id)
            .create(
                {
                    "product_id": product.id,
                    "location_id": self.location_b.id,
                    "product_uom_id": product.uom_id.id,
                    "product_qty": 1.0,
                }
            )
        )
        self.assertEqual(line_ctx.standard_price, 20.0)

    def test_get_price_uses_line_company(self):
        self.inventory.action_start()
        line = self.inventory.line_ids.filtered(lambda ln: ln.product_id == self.product)
        line.standard_price = 0.0
        self.assertEqual(line.get_price(), 20.0)
