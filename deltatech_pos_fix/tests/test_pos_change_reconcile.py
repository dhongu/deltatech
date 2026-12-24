from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.common import TestPoSCommon


@tagged("post_install", "-at_install")
class TestPosChangeReconcile(TestPoSCommon):
    """Factură POS plătită în numerar cu rest, când contul de creanțe POS
    este același cu contul de creanțe al clientului (4111 în planul RO)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.basic_config
        cls.company.account_default_pos_receivable_account_id = cls.receivable_account
        cls.customer.property_account_receivable_id = cls.receivable_account
        cls.product = cls.create_product("Produs rest", cls.categ_basic, 298.5)

    def _create_invoiced_order_with_change(self):
        order_data = self.create_ui_order_data(
            [(self.product, 1)],
            customer=self.customer,
            is_invoiced=True,
            payments=[(self.cash_pm1, 300.0)],
        )
        order_data["amount_return"] = -1.5
        order_id = self.env["pos.order"].sync_from_ui([order_data])["pos.order"][0]["id"]
        return self.env["pos.order"].browse(order_id)

    def _assert_invoice_paid(self, invoice):
        # În 20 plățile POS intră direct în factură (nu mai există mișcări de plată separate):
        # creanța facturii se închide în aceeași notă contabilă.
        self.assertEqual(invoice.state, "posted")
        self.assertIn(invoice.payment_state, ("paid", "in_payment"))
        self.assertTrue(invoice.currency_id.is_zero(invoice.amount_residual))
        receivable = invoice.line_ids.filtered(lambda line: line.account_id == self.receivable_account)
        self.assertTrue(receivable)
        self.assertTrue(invoice.currency_id.is_zero(sum(receivable.mapped("amount_residual"))))

    def test_invoice_paid_with_cash_change(self):
        self.open_new_session()
        order = self._create_invoiced_order_with_change()
        self.assertRecordValues(
            order.payment_ids.sorted("amount"),
            [{"amount": -1.5, "is_change": True}, {"amount": 300.0, "is_change": False}],
        )
        invoice = order.account_move
        self.assertEqual(invoice.amount_total, 298.5)
        self._assert_invoice_paid(invoice)

        cash_total = sum(order.payment_ids.filtered(lambda p: p.payment_method_id == self.cash_pm1).mapped("amount"))
        self.pos_session.close_session_from_ui({self.cash_pm1.id: cash_total})
        self.assertEqual(self.pos_session.state, "closed")
        self._assert_invoice_paid(invoice)

    def test_invoice_paid_without_change(self):
        """Fără rest selecția era deja corectă; rămâne neschimbată."""
        self.open_new_session()
        order_data = self.create_ui_order_data(
            [(self.product, 1)],
            customer=self.customer,
            is_invoiced=True,
            payments=[(self.cash_pm1, 298.5)],
        )
        order_id = self.env["pos.order"].sync_from_ui([order_data])["pos.order"][0]["id"]
        order = self.env["pos.order"].browse(order_id)
        self._assert_invoice_paid(order.account_move)
