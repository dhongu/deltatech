# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestPurchase(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_a = cls.env["res.partner"].create({"name": "Test"})

        seller_ids = [(0, 0, {"partner_id": cls.partner_a.id})]
        cls.product_a = cls.env["product.product"].create(
            {
                "name": "Test A",
                "type": "consu",
                "is_storable": True,
                "standard_price": 100,
                "list_price": 150,
                "seller_ids": seller_ids,
                "purchase_method": "purchase",
            }
        )
        cls.product_b = cls.env["product.product"].create(
            {
                "name": "Test B",
                "type": "consu",
                "is_storable": True,
                "standard_price": 100,
                "list_price": 150,
                "seller_ids": seller_ids,
                "purchase_method": "purchase",
            }
        )

    def _create_po(self):
        form_purchase = Form(self.env["purchase.order"])
        form_purchase.partner_id = self.partner_a
        with form_purchase.order_line.new() as po_line:
            po_line.product_id = self.product_a
            po_line.product_qty = 10
            po_line.price_unit = 10
        return form_purchase.save()

    def _assert_received_and_billed(self, po, action):
        self.assertEqual(po.state, "purchase")
        self.assertTrue(po.picking_ids)
        self.assertTrue(all(p.state == "done" for p in po.picking_ids))
        bill = self.env["account.move"].browse(action["res_id"])
        self.assertEqual(bill.invoice_line_ids.quantity, 10)

    def test_purchase_confirm_to_invoice(self):
        po = self._create_po()
        action = po.action_button_confirm_to_invoice()
        self._assert_received_and_billed(po, action)

    def test_purchase_sent_confirm_to_invoice(self):
        # FASTPUR-001: o cerere de oferta trimisa (sent) trebuie confirmata, receptionata si facturata
        po = self._create_po()
        po.write({"state": "sent"})
        action = po.action_button_confirm_to_invoice()
        self._assert_received_and_billed(po, action)

    def test_purchase_receive_method_confirm_to_invoice(self):
        # politica de facturare pe cantitatea receptionata
        self.product_a.purchase_method = "receive"
        po = self._create_po()
        action = po.action_button_confirm_to_invoice()
        self._assert_received_and_billed(po, action)

    def test_receipt_quantity_below_product_uom_rounding(self):
        # 1 g of a product kept in kg: the demand is rounded to 0 kg and nothing is reserved
        self.env["ir.config_parameter"].sudo().set_param("stock.propagate_uom", "1")
        uom_gram = self.env.ref("uom.product_uom_gram")
        self.product_a.uom_id = self.env.ref("uom.product_uom_kgm")
        po = self.env["purchase.order"].create(
            {
                "partner_id": self.partner_a.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product_a.id,
                            "product_uom_id": uom_gram.id,
                            "product_qty": 1,
                            "price_unit": 1,
                        }
                    )
                ],
            }
        )
        po.button_confirm()
        self.assertEqual(po.picking_ids.move_ids.product_qty, 0)
        po.receipt_to_stock()
        self.assertEqual(po.picking_ids.state, "done")
        self.assertEqual(po.order_line.qty_received, 1)

    def test_purchase_to_approve_stops(self):
        # comanda care necesita aprobare nu trebuie receptionata si nici facturata
        company = self.env.company
        company.write({"po_double_validation": "two_step", "po_double_validation_amount": 1})
        user = self.env["res.users"].create(
            {
                "name": "Purchase User",
                "login": "fast_purchase_user",
                "company_id": company.id,
                "company_ids": [(6, 0, company.ids)],
                "group_ids": [(6, 0, [self.env.ref("purchase.group_purchase_user").id])],
            }
        )
        po = self._create_po()
        with self.assertRaisesRegex(UserError, "could not be confirmed"):
            po.with_user(user).action_button_confirm_to_invoice()
        self.assertFalse(po.picking_ids)
        self.assertFalse(po.invoice_ids)

    def test_purchase_nothing_to_bill(self):
        po = self._create_po()
        po.action_button_confirm_to_invoice()
        with self.assertRaisesRegex(UserError, "nothing to bill"):
            po.action_button_confirm_to_invoice()

    def test_purchase_receipt_to_invoice(self):
        po = self._create_po()
        po.button_confirm()
        action = po.action_button_confirm_to_invoice()
        self._assert_received_and_billed(po, action)

    def test_purchase_confirm_notice(self):
        po = self._create_po()
        po.action_button_confirm_notice()
