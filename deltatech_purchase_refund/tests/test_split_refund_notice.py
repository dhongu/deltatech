# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import unittest

from odoo import Command, fields
from odoo.tests import TransactionCase, tagged

try:
    from odoo.addons.l10n_ro_stock_account.tests.common import TestROStockCommon
except ImportError:
    TestROStockCommon = None


@tagged("post_install", "-at_install")
class TestSplitRefundNotice(TestROStockCommon or TransactionCase):
    """Receipt and return on a delivery notice (Romania): both documents close account 408."""

    @classmethod
    def setUpClass(cls):
        if TestROStockCommon is None:
            raise unittest.SkipTest("l10n_ro_stock_account is not available")
        super().setUpClass()
        cls.env.company.purchase_split_refund = True

    def _validate(self, picking, quantities):
        picking.l10n_ro_notice = True
        for move in picking.move_ids:
            move.quantity = quantities.get(move.product_id, 0.0)
            move.picked = bool(move.quantity)
        picking.with_context(skip_backorder=True).button_validate()
        self.assertEqual(picking.state, "done")

    def _balance_408(self, products):
        lines = self.env["account.move.line"].search(
            [
                ("account_id", "=", self.env.company.l10n_ro_property_stock_picking_payable_account_id.id),
                ("parent_state", "=", "posted"),
                ("product_id", "in", products.ids),
            ]
        )
        return [
            self.env.company.currency_id.round(
                sum(lines.filtered(lambda line: line.product_id == product).mapped("balance"))
            )
            for product in products
        ]

    def _check_notice_order(self, currency, rate):
        kept = self.product_fifo
        returned = self.env["product.product"].create(
            {"name": "Returned on notice", "is_storable": True, "categ_id": kept.categ_id.id, "lst_price": 100.0}
        )
        products = kept | returned
        products.purchase_method = "receive"
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.supplier_1.id,
                "currency_id": currency.id,
                "picking_type_id": self.location.warehouse_id.in_type_id.id,
                "order_line": [
                    Command.create({"name": "Kept", "product_id": kept.id, "product_qty": 20, "price_unit": 100.0}),
                    Command.create(
                        {"name": "Returned", "product_id": returned.id, "product_qty": 10, "price_unit": 50.0}
                    ),
                ],
            }
        )
        order.button_confirm()
        receipt = order.picking_ids
        self._validate(receipt, {kept: 8, returned: 10})
        order.action_create_invoice()
        first_bill = order.invoice_ids
        first_bill.invoice_date = fields.Date.today()
        first_bill.action_post()
        self.assertEqual(self._balance_408(products), [0.0, 0.0])

        self._validate(order.picking_ids - receipt, {kept: 12})
        wizard = (
            self.env["stock.return.picking"].with_context(active_id=receipt.id, active_model="stock.picking").create({})
        )
        for line in wizard.product_return_moves:
            line.quantity = 3.0 if line.product_id == returned else 0.0
        self._validate(wizard._create_return(), {returned: 3})
        self.assertEqual(self._balance_408(products), [-1200.0 * rate, 150.0 * rate])

        order.action_create_invoice()
        documents = order.invoice_ids - first_bill
        self.assertEqual(sorted(documents.mapped("move_type")), ["in_invoice", "in_refund"])
        self.assertEqual(
            documents.invoice_line_ids.account_id,
            self.env.company.l10n_ro_property_stock_picking_payable_account_id,
        )
        documents.invoice_date = fields.Date.today()
        documents.action_post()
        self.assertFalse(order.order_line.filtered("qty_to_invoice"))
        product_lines = documents.invoice_line_ids.sorted("balance")
        self.assertRecordValues(
            product_lines,
            [{"product_id": returned.id, "balance": -150.0 * rate}, {"product_id": kept.id, "balance": 1200.0 * rate}],
        )
        return products

    def test_both_documents_close_408(self):
        products = self._check_notice_order(self.env.company.currency_id, 1.0)
        self.assertEqual(self._balance_408(products), [0.0, 0.0])

    def test_foreign_currency(self):
        self.env["res.currency.rate"].search([("currency_id", "=", self.eur.id)]).unlink()
        self.env["res.currency.rate"].create(
            {
                "currency_id": self.eur.id,
                "name": "2020-01-01",
                "company_id": self.env.company.root_id.id,
                "inverse_company_rate": 5.0,
            }
        )
        products = self._check_notice_order(self.eur, 5.0)
        # On the return, l10n_ro_stock_account may add a rate difference of its own, also without two documents.
        self.assertEqual(self._balance_408(products)[0], 0.0)
