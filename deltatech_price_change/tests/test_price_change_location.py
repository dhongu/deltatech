# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPriceChangeLocation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "Test price change location", "type": "consu", "is_storable": True, "list_price": 100}
        )
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        Location = cls.env["stock.location"]
        cls.location_a = Location.create(
            {"name": "A", "usage": "internal", "location_id": warehouse.view_location_id.id}
        )
        cls.location_b = Location.create(
            {"name": "B", "usage": "internal", "location_id": warehouse.view_location_id.id}
        )
        Quant = cls.env["stock.quant"]
        Quant._update_available_quantity(cls.product, cls.location_a, 5)
        Quant._update_available_quantity(cls.product, cls.location_b, 9)

    def _change(self, location):
        return self.env["product.price.change"].create(
            {
                "type": "product",
                "location_id": location.id,
                "line_ids": [(0, 0, {"product_id": self.product.id, "old_price": 100, "new_price": 110})],
            }
        )

    def test_location_change_recomputes_quantity(self):
        change = self._change(self.location_a)
        line = change.line_ids
        self.assertEqual(line.quantity, 5)

        change.location_id = self.location_b
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(line.quantity, 9)
        self.assertEqual(line.diff_amount, 90)

        change.action_confirm()
        self.assertEqual(change.state, "done")
        self.assertEqual(line.quantity, 9)
        self.assertEqual(line.diff_amount, 90)

    def test_confirm_takes_current_stock(self):
        change = self._change(self.location_a)
        line = change.line_ids
        self.assertEqual(line.quantity, 5)

        # the stock moves in another request, before the confirmation
        self.env["stock.quant"]._update_available_quantity(self.product, self.location_a, 2)
        self.env.flush_all()
        self.env.invalidate_all()
        change.action_confirm()
        self.assertEqual(line.quantity, 7)
        self.assertEqual(line.diff_amount, 70)
