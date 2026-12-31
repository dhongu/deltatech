from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestAccountInvoice(TransactionCase):
    def setUp(self):
        super().setUp()
        self.AccountMove = self.env["account.move"]
        self.PurchaseOrder = self.env["purchase.order"]
        self.StockPicking = self.env["stock.picking"]
        self.Partner = self.env["res.partner"]
        self.Product = self.env["product.product"]
        self.PurchaseOrderLine = self.env["purchase.order.line"]
        self.InvoiceLine = self.env["account.move.line"]
        self.UoM = self.env["uom.uom"]
        self.Tax = self.env["account.tax"]

        # Create test records
        self.partner = self.Partner.create({"name": "Test Partner"})
        self.uom_unit = self.UoM.search([("name", "=", "Units")], limit=1)
        self.tax = self.Tax.create({"name": "Test Tax", "amount": 15, "type_tax_use": "purchase"})
        self.product = self.Product.create(
            {
                "name": "Test Product",
                "is_storable": True,
                "uom_id": self.uom_unit.id,
            }
        )

    def test_action_post(self):
        # Create a draft invoice
        invoice = self.AccountMove.create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 5,
                            "price_unit": 100,
                            "tax_ids": [(6, 0, [self.tax.id])],
                            "product_uom_id": self.uom_unit.id,
                            "name": "Test Product",
                        },
                    )
                ],
            }
        )

        # First post: the purchase order is generated from the invoice and must be confirmed
        action = invoice.action_post()
        self.assertEqual(action.get("tag"), "display_notification")
        self.assertEqual(invoice.state, "draft")
        purchase_order = self.PurchaseOrder.search([("from_invoice_id", "=", invoice.id)])
        self.assertEqual(len(purchase_order), 1)
        purchase_order.button_confirm()

        # Second post: the invoice is posted and the ordered quantity is received in stock
        invoice.action_post()
        self.assertEqual(invoice.state, "posted")
        self.assertEqual(purchase_order.picking_ids.mapped("state"), ["done"])
        self.assertEqual(purchase_order.order_line.qty_received, 5)
        self.assertEqual(self.product.qty_available, 5)

    def test_add_to_purchase(self):
        # Create a draft invoice
        invoice = self.AccountMove.create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 5,
                            "price_unit": 100,
                            "tax_ids": [(6, 0, [self.tax.id])],
                            "product_uom_id": self.uom_unit.id,
                            "name": "Test Product",
                        },
                    )
                ],
            }
        )

        # Add to purchase order
        invoice.add_to_purchase()

        # Verify the creation of a purchase order
        purchase_order = self.PurchaseOrder.search([("from_invoice_id", "=", invoice.id)])
        self.assertTrue(purchase_order, "Purchase order should be created from the invoice.")

    def _create_confirmed_purchase(self, qty=5):
        purchase_order = self.PurchaseOrder.create(
            {
                "partner_id": self.partner.id,
                "date_order": "2024-07-30",
            }
        )
        self.PurchaseOrderLine.create(
            {
                "order_id": purchase_order.id,
                "product_id": self.product.id,
                "product_qty": qty,
                "uom_id": self.uom_unit.id,
                "price_unit": 100,
                "name": "Test Product",
            }
        )
        purchase_order.button_confirm()
        return purchase_order

    def _partial_bill(self, order, extra_products):
        return self.AccountMove.create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "purchase_line_id": order.order_line.id,
                            "product_id": self.product.id,
                            "quantity": 5,
                            "price_unit": 100,
                        },
                    ),
                    *[
                        (0, 0, {"product_id": product.id, "quantity": 2, "price_unit": 50})
                        for product in extra_products
                    ],
                ],
            }
        )

    def test_partial_bill_does_not_duplicate_order_or_receipt(self):
        order = self._create_confirmed_purchase()
        original = order.order_line
        other = self.Product.create({"name": "Already ordered", "is_storable": True})
        new = self.Product.create({"name": "Additional product", "is_storable": True})
        invoice = self._partial_bill(order, [new, other])
        existing = original.copy({"order_id": order.id, "product_id": other.id, "product_qty": 2})
        moves = order.picking_ids.move_ids
        with self.assertRaisesRegex(UserError, "Already ordered"):
            invoice.action_post()
        self.assertEqual(invoice.state, "draft")
        self.assertEqual(order.order_line, original | existing)
        self.assertEqual(order.picking_ids.move_ids, moves)
        self.assertEqual(invoice.invoice_line_ids.purchase_line_id, original)
        self.assertFalse(any(order.order_line.mapped("qty_received")))

    def test_partial_bill_adds_new_product_once(self):
        order = self._create_confirmed_purchase()
        new = self.Product.create({"name": "Additional product", "is_storable": True})
        invoice = self._partial_bill(order, [new])
        invoice.add_to_purchase()
        invoice.add_to_purchase()
        self.assertEqual(len(order.order_line), 2)
        self.assertEqual(invoice.invoice_line_ids.purchase_line_id, order.order_line)

    def test_partial_bill_adds_extra_line_of_fully_billed_product(self):
        """The order line is fully billed here: free goods of the same product are an addition."""
        order = self._create_confirmed_purchase()
        original = order.order_line
        invoice = self._partial_bill(order, [self.product])
        invoice.add_to_purchase()
        extra = order.order_line - original
        self.assertEqual(len(extra), 1)
        self.assertEqual(extra.product_qty, 2)
        self.assertEqual(original.product_qty, 5)
        self.assertEqual(invoice.invoice_line_ids.purchase_line_id, original | extra)

    def test_partial_bill_blocks_product_with_quantity_left_to_bill(self):
        """10 ordered, 5 matched: the other bill line belongs to the quantity already ordered."""
        order = self._create_confirmed_purchase(qty=10)
        original = order.order_line
        invoice = self._partial_bill(order, [self.product])
        with self.assertRaisesRegex(UserError, "Test Product"):
            invoice.action_post()
        self.assertEqual(order.order_line, original)
        self.assertEqual(original.product_qty, 10)

    def test_partial_bill_converts_price_to_reused_order_currency(self):
        """A foreign-currency bill adds its lines to the reused order at the converted price (#4130)."""
        company_currency = self.env.company.currency_id
        foreign = self.env.ref("base.EUR") if company_currency != self.env.ref("base.EUR") else self.env.ref("base.USD")
        foreign.active = True
        # 2 foreign units for 1 company unit: 100 on the bill is 50 on the order
        self.env["res.currency.rate"].create(
            {"name": "2024-07-31", "rate": 2.0, "currency_id": foreign.id, "company_id": self.env.company.id}
        )
        order = self._create_confirmed_purchase()
        order.order_line.price_unit = 50
        self.assertEqual(order.currency_id, company_currency)
        new = self.Product.create({"name": "Additional product", "is_storable": True})
        invoice = self.AccountMove.create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "currency_id": foreign.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "purchase_line_id": order.order_line.id,
                            "product_id": self.product.id,
                            "quantity": 5,
                            "price_unit": 100,
                            "tax_ids": [(5, 0, 0)],
                        },
                    ),
                    (0, 0, {"product_id": new.id, "quantity": 1, "price_unit": 100, "tax_ids": [(5, 0, 0)]}),
                ],
            }
        )
        invoice.add_to_purchase()
        added = order.order_line.filtered(lambda line: line.product_id == new)
        self.assertEqual(len(added), 1, "The existing order is reused.")
        self.assertAlmostEqual(added.price_unit, 50.0)

    def _assert_received(self, purchase_order, qty, location=None):
        receipts = purchase_order.picking_ids.filtered(lambda p: p.picking_type_id.code == "incoming")
        self.assertEqual(receipts.mapped("state"), ["done"], "The receipt should be validated, without backorder.")
        self.assertEqual(receipts.move_ids.filtered(lambda m: m.state == "done").mapped("quantity"), [qty])
        self.assertEqual(purchase_order.order_line.qty_received, qty)
        if location:
            self.assertEqual(self.product.with_context(location=location.id).qty_available, qty)

    def test_receipt_to_stock(self):
        # In O19 the supplier receipt is reserved in full at confirmation (quantity == demand)
        purchase_order = self._create_confirmed_purchase()
        receipt = purchase_order.picking_ids
        self.assertEqual(receipt.move_ids.quantity, 5)

        purchase_order.receipt_to_stock()

        self._assert_received(purchase_order, 5)
        self.assertEqual(self.product.qty_available, 5)

    def test_receipt_to_stock_partial_quantity(self):
        # A partially entered quantity is completed up to the ordered (invoiced) quantity
        purchase_order = self._create_confirmed_purchase()
        purchase_order.picking_ids.move_ids.quantity = 2

        purchase_order.receipt_to_stock()

        self._assert_received(purchase_order, 5)
        self.assertEqual(self.product.qty_available, 5)

    def test_receipt_to_stock_zero_quantity(self):
        # No quantity on the move: the ordered quantity is received
        purchase_order = self._create_confirmed_purchase()
        purchase_order.picking_ids.move_ids.quantity = 0

        purchase_order.receipt_to_stock()

        self._assert_received(purchase_order, 5)

    def test_receipt_to_stock_two_steps(self):
        # Receipt in 2 steps: the receipt move is chained to the internal move (move_dest_ids)
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        warehouse.reception_steps = "two_steps"
        purchase_order = self._create_confirmed_purchase()

        purchase_order.receipt_to_stock()

        self._assert_received(purchase_order, 5, location=warehouse.wh_input_stock_loc_id)

    def _tax_included_bill(self, tax, extra_line_vals=None):
        line_vals = {"product_id": self.product.id, "quantity": 1, "price_unit": 121, "tax_ids": [(6, 0, tax.ids)]}
        line_vals.update(extra_line_vals or {})
        return self.AccountMove.create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "document_tax_mode": "tax_included",
                "invoice_line_ids": [(0, 0, line_vals)],
            }
        )

    def test_generated_order_keeps_bill_tax_mode(self):
        """A tax-included bill must not become an order that taxes the gross price again (#4129)."""
        self.env.company.account_price_include = "tax_excluded"
        tax = self.Tax.create({"name": "VAT 21", "amount": 21, "type_tax_use": "purchase"})
        invoice = self._tax_included_bill(tax)
        self.assertEqual((invoice.amount_untaxed, invoice.amount_tax, invoice.amount_total), (100, 21, 121))

        invoice.add_to_purchase()

        order = self.PurchaseOrder.search([("from_invoice_id", "=", invoice.id)])
        self.assertEqual(order.document_tax_mode, "tax_included")
        self.assertEqual(order.order_line.price_unit, 121)
        self.assertEqual((order.amount_untaxed, order.amount_tax, order.amount_total), (100, 21, 121))

    def test_existing_order_with_other_tax_mode_is_blocked(self):
        """Lines added to a linked order would change meaning if the order uses another tax mode."""
        self.env.company.account_price_include = "tax_excluded"
        order = self._create_confirmed_purchase()
        new = self.Product.create({"name": "Additional product", "is_storable": True})
        invoice = self._partial_bill(order, [new])
        invoice.document_tax_mode = "tax_included"
        with self.assertRaisesRegex(UserError, "same tax mode"):
            invoice.add_to_purchase()
        self.assertEqual(len(order.order_line), 1)

    def _analytic_bill(self, applicability):
        plan = self.env["account.analytic.plan"].create(
            {"name": "Test Plan 4206", "default_applicability": applicability}
        )
        analytic_account = self.env["account.analytic.account"].create(
            {"name": "Test Analytic 4206", "plan_id": plan.id}
        )
        invoice = self.AccountMove.create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 5,
                            "price_unit": 100,
                            "tax_ids": [(6, 0, [self.tax.id])],
                            "analytic_distribution": {str(analytic_account.id): 100.0},
                        },
                    )
                ],
            }
        )
        return invoice, analytic_account

    def test_analytic_distribution_reaches_the_order(self):
        """The generated order line keeps the analytic distribution of the bill line (#4206)."""
        invoice, analytic_account = self._analytic_bill("optional")

        invoice.add_to_purchase()

        order_line = invoice.invoice_line_ids.purchase_line_id
        self.assertTrue(order_line)
        self.assertEqual(order_line.analytic_distribution, {str(analytic_account.id): 100.0})
        self.assertEqual(order_line.analytic_distribution, invoice.invoice_line_ids.analytic_distribution)

    def test_mandatory_analytic_plan_does_not_block_confirmation(self):
        """With a mandatory plan the generated order can be confirmed and the bill posted (#4206)."""
        invoice, analytic_account = self._analytic_bill("mandatory")

        invoice.action_post()
        order = self.PurchaseOrder.search([("from_invoice_id", "=", invoice.id)])
        order.with_context(validate_analytic=True).button_confirm()
        self.assertEqual(order.state, "purchase")
        self.assertEqual(order.order_line.analytic_distribution, {str(analytic_account.id): 100.0})

        invoice.with_context(validate_analytic=True).action_post()
        self.assertEqual(invoice.state, "posted")


class TestStockPicking(TransactionCase):
    def setUp(self):
        super().setUp()
        self.StockPicking = self.env["stock.picking"]
        self.PurchaseOrder = self.env["purchase.order"]
        self.PurchaseOrderLine = self.env["purchase.order.line"]
        self.Partner = self.env["res.partner"]
        self.Product = self.env["product.product"]
        self.UoM = self.env["uom.uom"]
        self.Tax = self.env["account.tax"]

        # Create test records
        self.partner = self.Partner.create({"name": "Test Partner"})
        self.uom_unit = self.UoM.search([("name", "=", "Units")], limit=1)
        self.product = self.Product.create(
            {
                "name": "Test Product",
                "is_storable": True,
                "uom_id": self.uom_unit.id,
            }
        )

    def test_create_return_picking(self):
        # Create a purchase order with a return picking
        purchase_order = self.PurchaseOrder.create(
            {
                "partner_id": self.partner.id,
                "date_order": "2024-07-30",
            }
        )

        self.PurchaseOrderLine.create(
            {
                "order_id": purchase_order.id,
                "product_id": self.product.id,
                "product_qty": -5,
                "uom_id": self.uom_unit.id,
                "price_unit": 100,
            }
        )

        purchase_order._create_picking()

        # Verify the creation of a return picking
        picking = self.StockPicking.search([("origin", "=", purchase_order.name)])
        self.assertTrue(picking, "Return picking should be created from the purchase order.")
        self.assertEqual(
            picking.picking_type_id,
            purchase_order.picking_type_id.return_picking_type_id,
            "Picking type should be return picking type.",
        )

    def _return_order(self, qty, uom=None, partner=None):
        purchase_order = self.PurchaseOrder.create(
            {"partner_id": (partner or self.partner).id, "date_order": "2024-07-30"}
        )
        self.PurchaseOrderLine.create(
            {
                "order_id": purchase_order.id,
                "product_id": self.product.id,
                "product_qty": qty,
                "uom_id": (uom or self.uom_unit).id,
                "price_unit": 100,
            }
        )
        return purchase_order

    def _return_moves(self, purchase_order):
        return self.StockPicking.search([("origin", "=", purchase_order.name)]).move_ids

    def test_return_moves_count_existing_returns(self):
        """The quantity already returned is subtracted from the requested return"""
        purchase_order = self._return_order(-5)
        purchase_order._create_picking()
        self.assertEqual(self._return_moves(purchase_order).product_uom_qty, 5)

        line = purchase_order.order_line
        line.product_qty = -7
        picking = self._return_moves(purchase_order).picking_id
        vals = line.with_context(return_picking=True)._prepare_stock_moves(picking)
        # 5 already returned, only the 2 extra units are requested
        self.assertEqual([v["product_uom_qty"] for v in vals], [2])

        line.product_qty = -5
        self.assertEqual(line.with_context(return_picking=True)._prepare_stock_moves(picking), [])

    def test_return_keeps_purchase_unit(self):
        """With propagated units, a return of 2 dozens moves 24 units"""
        self.env["ir.config_parameter"].sudo().set_bool("stock.propagate_uom", True)
        uom_dozen = self.env.ref("uom.product_uom_dozen")
        purchase_order = self._return_order(-2, uom=uom_dozen)
        purchase_order._create_picking()
        move = self._return_moves(purchase_order)
        self.assertEqual(move.uom_id, uom_dozen)
        self.assertEqual(move.product_uom_qty, 2)
        self.assertEqual(move.product_qty, 24)

    def test_return_converted_to_product_unit(self):
        """Without propagated units the return is expressed in the product unit"""
        self.env["ir.config_parameter"].sudo().set_bool("stock.propagate_uom", False)
        purchase_order = self._return_order(-2, uom=self.env.ref("uom.product_uom_dozen"))
        purchase_order._create_picking()
        move = self._return_moves(purchase_order)
        self.assertEqual(move.uom_id, self.uom_unit)
        self.assertEqual(move.product_uom_qty, 24)

    def test_create_return_pickings_for_several_orders(self):
        """Several orders with returns are processed together"""
        other_partner = self.Partner.create({"name": "Other Return Partner"})
        orders = self._return_order(-3) | self._return_order(-4, partner=other_partner)
        orders._create_picking()
        for order, partner, qty in zip(orders, [self.partner, other_partner], [3, 4], strict=True):
            picking = self.StockPicking.search([("origin", "=", order.name)])
            self.assertEqual(len(picking), 1)
            self.assertEqual(picking.partner_id, partner)
            self.assertEqual(picking.location_dest_id, partner.property_stock_supplier)
            self.assertEqual(picking.move_ids.product_uom_qty, qty)


class TestInvoiceDiscount(TransactionCase):
    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Test Partner Discount"})
        self.uom_unit = self.env.ref("uom.product_uom_unit")
        category = self.env["product.category"].create({"name": "AVCO", "property_cost_method": "average"})
        self.product = self.env["product.product"].create(
            {"name": "Test Product Discount", "is_storable": True, "categ_id": category.id, "standard_price": 0}
        )

    def test_invoice_line_discount_reaches_purchase_and_stock_cost(self):
        # Vendor bill 5 x 100 with 10% discount: the stock must be valued at the net price, 90
        invoice = self.env["account.move"].create(
            {
                "partner_id": self.partner.id,
                "move_type": "in_invoice",
                "invoice_date": "2024-07-31",
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 5,
                            "price_unit": 100,
                            "discount": 10,
                            "tax_ids": [(5, 0, 0)],
                            "product_uom_id": self.uom_unit.id,
                            "name": "Test Product Discount",
                        },
                    )
                ],
            }
        )
        invoice.action_post()
        purchase_order = self.env["purchase.order"].search([("from_invoice_id", "=", invoice.id)])
        purchase_order.button_confirm()
        invoice.action_post()

        self.assertEqual(invoice.state, "posted")
        self.assertAlmostEqual(self.product.standard_price, 90.0)
        self.assertAlmostEqual(purchase_order.order_line.price_subtotal, invoice.invoice_line_ids.price_subtotal)

    def test_add_to_purchase_uses_invoice_company(self):
        """The generated purchase order belongs to the invoice company, not the active one (#3539)."""
        company_b = self.env["res.company"].create({"name": "Receipt Company B"})
        journal_b = self.env["account.journal"].create(
            {"name": "Purchase B", "code": "PURB", "type": "purchase", "company_id": company_b.id}
        )
        account_b = self.env["account.account"].create(
            {"name": "Expense B", "code": "600B", "account_type": "expense", "company_ids": [(6, 0, company_b.ids)]}
        )
        payable_b = self.env["account.account"].create(
            {
                "name": "Payable B",
                "code": "401B",
                "account_type": "liability_payable",
                "reconcile": True,
                "company_ids": [(6, 0, company_b.ids)],
            }
        )
        self.partner.with_company(company_b).property_account_payable_id = payable_b
        env = self.env(context=dict(self.env.context, allowed_company_ids=[self.env.company.id, company_b.id]))
        invoice = (
            env["account.move"]
            .with_company(company_b)
            .create(
                {
                    "partner_id": self.partner.id,
                    "move_type": "in_invoice",
                    "journal_id": journal_b.id,
                    "invoice_date": "2024-07-31",
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "product_id": self.product.id,
                                "quantity": 2,
                                "price_unit": 10,
                                "name": "P",
                                "account_id": account_b.id,
                            },
                        )
                    ],
                }
            )
        )
        self.assertEqual(invoice.company_id, company_b)
        # the active company stays the first allowed one
        invoice.with_env(env).add_to_purchase()
        order = self.env["purchase.order"].with_company(company_b).search([("from_invoice_id", "=", invoice.id)])
        self.assertEqual(len(order), 1)
        self.assertEqual(order.company_id, company_b)
