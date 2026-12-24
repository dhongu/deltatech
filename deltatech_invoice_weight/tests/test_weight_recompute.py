from odoo import Command, fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestWeightRecompute(TransactionCase):
    """The document weights follow the line quantities after creation (issue #4131)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "Recompute Weight Product", "weight": 1.5, "l10n_ro_net_weight": 1.2}
        )
        cls.product_2 = cls.env["product.product"].create(
            {"name": "Recompute Weight Product 2", "weight": 2.0, "l10n_ro_net_weight": 1.0}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Recompute Weight Partner"})

    def _assert_weights(self, record, gross_field, gross, net):
        record.env.flush_all()
        record.invalidate_recordset()
        self.assertAlmostEqual(record[gross_field], gross)
        self.assertAlmostEqual(record.weight_net, net)

    def test_sale_order_quantity_edit(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 10})],
            }
        )
        self._assert_weights(order, "weight_gross", 15.0, 12.0)
        order.order_line.product_uom_qty = 20
        self._assert_weights(order, "weight_gross", 30.0, 24.0)
        order.write({"order_line": [Command.create({"product_id": self.product_2.id, "product_uom_qty": 5})]})
        self._assert_weights(order, "weight_gross", 40.0, 29.0)
        order.write({"order_line": [Command.delete(order.order_line[0].id)]})
        self._assert_weights(order, "weight_gross", 10.0, 5.0)

    def test_purchase_order_quantity_edit(self):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_qty": 10,
                            "price_unit": 100,
                            "date_planned": fields.Datetime.now(),
                        }
                    )
                ],
            }
        )
        self._assert_weights(order, "weight_gross", 15.0, 12.0)
        order.order_line.product_qty = 20
        self._assert_weights(order, "weight_gross", 30.0, 24.0)

    def test_invoice_quantity_edit(self):
        for move_type in ("out_invoice", "in_invoice"):
            invoice = self.env["account.move"].create(
                {
                    "move_type": move_type,
                    "partner_id": self.partner.id,
                    "invoice_date": fields.Date.today(),
                    "invoice_line_ids": [
                        Command.create({"product_id": self.product.id, "quantity": 10, "price_unit": 100})
                    ],
                }
            )
            self._assert_weights(invoice, "weight", 15.0, 12.0)
            invoice.invoice_line_ids.quantity = 20
            self._assert_weights(invoice, "weight", 30.0, 24.0)

    def test_manual_weight_kept_until_lines_change(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 10})],
            }
        )
        order.weight_gross = 17.0
        self._assert_weights(order, "weight_gross", 17.0, 12.0)
        # changing the product weight does not rewrite existing documents
        self.product.weight = 3.0
        self._assert_weights(order, "weight_gross", 17.0, 12.0)
        order.order_line.product_uom_qty = 20
        self._assert_weights(order, "weight_gross", 60.0, 24.0)
