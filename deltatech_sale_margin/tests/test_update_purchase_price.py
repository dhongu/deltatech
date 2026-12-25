# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestUpdatePurchasePrice(TransactionCase):
    """MARGIN-003 / MARGIN-004: refreshing the cost of invoice lines (issues #3742, #3743)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.sale_margin_check_mode = "off"
        cls.partner = cls.env["res.partner"].create({"name": "Update cost customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Update cost product", "type": "consu", "list_price": 10.0, "standard_price": 3.0}
        )
        cls.dozen = cls.env.ref("uom.product_uom_dozen")

    def _invoice(self, move_type="out_invoice", uom=None, price=100.0, post=True):
        vals = {"product_id": self.product.id, "quantity": 1, "price_unit": price, "tax_ids": [(5, 0, 0)]}
        if uom:
            vals["product_uom_id"] = uom.id
        move = self.env["account.move"].create(
            {"move_type": move_type, "partner_id": self.partner.id, "invoice_line_ids": [(0, 0, vals)]}
        )
        if post:
            move.action_post()
        return move, move.invoice_line_ids

    def _wizard(self, line, price_from_doc):
        row = self.env["sale.margin.report"].search([("id", "=", line.id)])
        wizard = self.env["commission.update.purchase.price"].create(
            {"price_from_doc": price_from_doc, "invoice_line_ids": [(6, 0, row.ids)]}
        )
        wizard.do_compute()

    def test_manual_cost_kept_without_delivery(self):
        _move, line = self._invoice()
        line.purchase_price = 7.0
        self.product.standard_price = 5.0
        self.assertIsNone(line._purchase_price_from_document())
        self._wizard(line, True)
        self.assertEqual(line.purchase_price, 7.0)

    def test_wizard_product_cost_in_line_unit(self):
        _move, line = self._invoice(uom=self.dozen)
        self._wizard(line, False)
        self.assertAlmostEqual(line.purchase_price, 36.0)

    def test_wizard_credit_note_price_reduction_keeps_zero(self):
        _move, line = self._invoice("out_refund", price=50.0)
        self.assertEqual(line.purchase_price, 0.0)
        self._wizard(line, False)
        self.assertEqual(line.purchase_price, 0.0)

    def test_cron_keeps_manual_cost_without_delivery(self):
        _move, line = self._invoice()
        line.purchase_price = 7.0
        self.product.standard_price = 5.0
        self.env.flush_all()
        self.env["sale.margin.report"].cron_update_purchase_price()
        self.assertEqual(line.purchase_price, 7.0)

    def test_wizard_reversal_takes_the_invoice_cost(self):
        move, line = self._invoice()
        line.purchase_price = 7.0
        credit = move._reverse_moves()
        credit.action_post()
        credit_line = credit.invoice_line_ids
        credit_line.purchase_price = 1.0
        for price_from_doc in (False, True):
            self._wizard(credit_line, price_from_doc)
            self.assertEqual(credit_line.purchase_price, 7.0)
