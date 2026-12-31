# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPriceChangeNestedLocation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "Test price change nested location", "type": "consu", "is_storable": True, "list_price": 10}
        )
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        Location = cls.env["stock.location"]
        cls.parent_location = Location.create(
            {"name": "Nested parent", "usage": "internal", "location_id": warehouse.view_location_id.id}
        )
        cls.child_location = Location.create(
            {"name": "Nested child", "usage": "internal", "location_id": cls.parent_location.id}
        )
        Quant = cls.env["stock.quant"]
        Quant._update_available_quantity(cls.product, cls.parent_location, 5)
        Quant._update_available_quantity(cls.product, cls.child_location, 9)

    def test_location_documents_do_not_overlap(self):
        change = self.env["product.price.change"].create(
            {
                "type": "product",
                "line_ids": [(0, 0, {"product_id": self.product.id, "old_price": 10, "new_price": 12})],
            }
        )
        change.action_confirm()

        parts = change.child_ids.filtered(lambda doc: doc.location_id in (self.parent_location | self.child_location))
        self.assertEqual(len(parts), 2)
        parent_doc = parts.filtered(lambda doc: doc.location_id == self.parent_location)
        child_doc = parts.filtered(lambda doc: doc.location_id == self.child_location)
        self.assertEqual(parent_doc.line_ids.quantity, 5)
        self.assertEqual(parent_doc.line_ids.diff_amount, 10)
        self.assertEqual(child_doc.line_ids.quantity, 9)
        self.assertEqual(child_doc.line_ids.diff_amount, 18)
        self.assertEqual(sum(parts.line_ids.mapped("quantity")), 14)
        self.assertEqual(sum(parts.line_ids.mapped("diff_amount")), 28)
