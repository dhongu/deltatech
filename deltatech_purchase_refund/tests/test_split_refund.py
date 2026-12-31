# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, fields
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestSplitRefund(AccountTestInvoicingCommon):
    """Create Bill on orders with both quantities to bill and quantities to refund."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        cls.company.purchase_split_refund = True
        cls.currency = cls.company_data["currency"]
        cls.foreign_currency = cls.setup_other_currency("EUR", rates=[("2016-01-01", 2.0)])
        cls.tax = cls.company_data["default_tax_purchase"]
        cls.kept, cls.returned = cls.env["product.product"].create(
            [
                {"name": name, "type": "consu", "purchase_method": "receive", "supplier_taxes_id": cls.tax.ids}
                for name in ("Goods Kept", "Goods Returned")
            ]
        )

    @classmethod
    def _line(cls, product, quantity, price, **values):
        return Command.create(
            {
                "product_id": product.id,
                "product_qty": quantity,
                "price_unit": price,
                "tax_ids": [Command.set(cls.tax.ids)],
                **values,
            }
        )

    @classmethod
    def _section(cls, name, sequence, display_type="line_section"):
        return Command.create({"display_type": display_type, "name": name, "product_qty": 0, "sequence": sequence})

    @classmethod
    def _create_order(cls, lines=None, currency=None, partner=None):
        order = cls.env["purchase.order"].create(
            {
                "partner_id": (partner or cls.partner_a).id,
                "currency_id": (currency or cls.currency).id,
                "order_line": lines or [cls._line(cls.kept, 20, 100.0), cls._line(cls.returned, 10, 50.0)],
            }
        )
        order.button_confirm()
        return order

    @classmethod
    def _receive(cls, order, quantities):
        """Receive the given quantities; the rest stays on a backorder."""
        picking = order.picking_ids.filtered(lambda picking: picking.state not in ("done", "cancel"))
        for move in picking.move_ids:
            move.quantity = quantities.get(move.product_id, 0.0)
            move.picked = bool(move.quantity)
        picking.with_context(skip_backorder=True).button_validate()
        return picking

    @classmethod
    def _return(cls, picking, product, quantity):
        wizard = (
            cls.env["stock.return.picking"].with_context(active_id=picking.id, active_model="stock.picking").create({})
        )
        for line in wizard.product_return_moves:
            line.quantity = quantity if line.product_id == product else 0.0
        return_picking = wizard._create_return()
        return_picking.move_ids.quantity = quantity
        return_picking.button_validate()

    @classmethod
    def _create_mixed_order(cls, lines=None, currency=None, partner=None):
        """12 units to bill at 100 (8 of 20 are billed) and 3 units of 10 returned at 50."""
        order = cls._create_order(lines, currency, partner)
        picking = cls._receive(order, {cls.kept: 8, cls.returned: 10})
        order.action_create_invoice()
        order.invoice_ids.invoice_date = fields.Date.today()
        order.invoice_ids.action_post()
        cls._receive(order, {cls.kept: 12})
        cls._return(picking, cls.returned, 3)
        return order

    def _bill_again(self, orders):
        """Click Create Bill and return the new (bill, credit note) and the action."""
        previous = orders.invoice_ids
        action = orders.action_create_invoice()
        moves = orders.invoice_ids - previous
        return (
            moves.filtered(lambda move: move.move_type == "in_invoice"),
            moves.filtered(lambda move: move.move_type == "in_refund"),
            action,
        )

    def _order_line(self, order, product):
        return order.order_line.filtered(lambda line: line.product_id == product)

    def _post(self, moves):
        moves.invoice_date = fields.Date.today()
        moves.action_post()

    def test_option_is_off_by_default(self):
        self.assertFalse(self.env["res.company"].create({"name": "New Company"}).purchase_split_refund)

    def test_setting(self):
        self.env["res.config.settings"].create({"purchase_split_refund": False}).execute()
        self.assertFalse(self.env.company.purchase_split_refund)

    def test_option_off_keeps_one_document(self):
        self.company.purchase_split_refund = False
        order = self._create_mixed_order()
        bill, refund, _action = self._bill_again(order)
        self.assertFalse(refund)
        self.assertRecordValues(bill.invoice_line_ids, [{"quantity": 12.0}, {"quantity": -3.0}])

    def test_mixed_order(self):
        order = self._create_mixed_order()
        bill, refund, action = self._bill_again(order)
        self.assertRecordValues(bill, [{"amount_untaxed": 1200.0, "partner_id": self.partner_a.id, "state": "draft"}])
        self.assertRecordValues(
            bill.invoice_line_ids,
            [{"product_id": self.kept.id, "quantity": 12.0, "price_unit": 100.0, "balance": 1200.0}],
        )
        self.assertRecordValues(refund, [{"amount_untaxed": 150.0, "partner_id": self.partner_a.id, "state": "draft"}])
        self.assertRecordValues(
            refund.invoice_line_ids,
            [{"product_id": self.returned.id, "quantity": 3.0, "price_unit": 50.0, "balance": -150.0}],
        )
        self.assertEqual(refund.invoice_line_ids.tax_ids, self.tax)
        self.assertRecordValues(bill | refund, [{"invoice_origin": order.name}] * 2)
        self.assertEqual(action["domain"], [("id", "in", (bill | refund).ids)])
        # the return belongs to an older bill, not to the one created now
        self.assertFalse(refund.reversed_entry_id)

    def test_link_in_chatter(self):
        bill, refund, _action = self._bill_again(self._create_mixed_order())
        for move, other in ((bill, refund), (refund, bill)):
            bodies = " ".join(move.message_ids.mapped("body"))
            self.assertIn(f'data-oe-id="{other.id}"', bodies.replace("'", '"'))
            self.assertNotIn("&lt;a", bodies)

    def test_order_fully_billed(self):
        order = self._create_mixed_order()
        bill, refund, _action = self._bill_again(order)
        # drafts count as billed, exactly as in the standard
        for _step in range(2):
            self.assertRecordValues(
                order.order_line,
                [
                    {"qty_received": 20.0, "qty_invoiced": 20.0, "qty_to_invoice": 0.0},
                    {"qty_received": 7.0, "qty_invoiced": 7.0, "qty_to_invoice": 0.0},
                ],
            )
            self.assertEqual(order.invoice_status, "invoiced")
            if bill.state == "draft":
                self._post(bill | refund)

    def test_bill_again_without_duplicates(self):
        order = self._create_mixed_order()
        self._bill_again(order)
        moves = order.invoice_ids
        try:
            order.action_create_invoice()
        except Exception as error:  # deltatech_purchase_create_bill_button refuses an empty bill
            self.assertIn("nothing to bill", str(error))
        self.assertFalse((order.invoice_ids - moves).invoice_line_ids.filtered("quantity"))
        self.assertEqual(self._order_line(order, self.kept).qty_invoiced, 20.0)
        self.assertEqual(self._order_line(order, self.returned).qty_invoiced, 7.0)

    def test_cancelled_refund_is_created_again_alone(self):
        order = self._create_mixed_order()
        _bill, refund, _action = self._bill_again(order)
        refund.button_cancel()
        bill, refund, _action = self._bill_again(order)
        self.assertFalse(bill)
        self.assertEqual(refund.invoice_line_ids.filtered("quantity").mapped("quantity"), [3.0])

    def test_negative_total(self):
        """The standard would switch the whole document and give the bill lines a negative quantity."""
        lines = [self._line(self.kept, 20, 1.0), self._line(self.returned, 10, 500.0)]
        bill, refund, _action = self._bill_again(self._create_mixed_order(lines))
        self.assertRecordValues(bill.invoice_line_ids, [{"quantity": 12.0, "price_subtotal": 12.0}])
        self.assertRecordValues(refund.invoice_line_ids, [{"quantity": 3.0, "price_subtotal": 1500.0}])

    def test_return_without_value(self):
        lines = [self._line(self.kept, 20, 100.0), self._line(self.returned, 10, 0.0)]
        order = self._create_mixed_order(lines)
        bill, refund, _action = self._bill_again(order)
        self.assertRecordValues(bill.invoice_line_ids, [{"quantity": 12.0}])
        self.assertRecordValues(refund, [{"move_type": "in_refund", "amount_total": 0.0}])
        self.assertRecordValues(refund.invoice_line_ids, [{"quantity": 3.0}])
        self.assertEqual(self._order_line(order, self.returned).qty_invoiced, 7.0)

    def test_foreign_currency(self):
        bill, refund, _action = self._bill_again(self._create_mixed_order(currency=self.foreign_currency))
        self.assertRecordValues(bill | refund, [{"currency_id": self.foreign_currency.id}] * 2)
        self.assertRecordValues(
            bill.invoice_line_ids, [{"quantity": 12.0, "amount_currency": 1200.0, "balance": 600.0}]
        )
        self.assertRecordValues(
            refund.invoice_line_ids, [{"quantity": 3.0, "amount_currency": -150.0, "balance": -75.0}]
        )

    def test_discount(self):
        lines = [self._line(self.kept, 20, 100.0, discount=10.0), self._line(self.returned, 10, 50.0, discount=20.0)]
        bill, refund, _action = self._bill_again(self._create_mixed_order(lines))
        self.assertRecordValues(bill.invoice_line_ids, [{"discount": 10.0, "price_subtotal": 1080.0}])
        self.assertRecordValues(refund.invoice_line_ids, [{"discount": 20.0, "price_subtotal": 120.0}])

    def test_ordered_quantities(self):
        """On ordered quantities, the refund comes from the reduced quantity of the order line."""
        (self.kept | self.returned).purchase_method = "purchase"
        order = self._create_order()
        order.action_create_invoice()
        self._order_line(order, self.kept).product_qty = 32
        self._order_line(order, self.returned).product_qty = 7
        bill, refund, _action = self._bill_again(order)
        self.assertRecordValues(bill.invoice_line_ids, [{"product_id": self.kept.id, "quantity": 12.0}])
        self.assertRecordValues(refund.invoice_line_ids, [{"product_id": self.returned.id, "quantity": 3.0}])
        self.assertEqual(order.order_line.mapped("qty_to_invoice"), [0.0, 0.0])

    def test_sections_and_notes(self):
        lines = [
            self._section("General note", 1, "line_note"),
            self._section("Kept section", 10),
            self._line(self.kept, 20, 100.0, sequence=13),
            self._section("Kept note", 14, "line_note"),
            self._section("Returned section", 20),
            self._line(self.returned, 10, 50.0, sequence=21),
            self._section("Returned note", 22, "line_note"),
        ]
        bill, refund, _action = self._bill_again(self._create_mixed_order(lines))
        bill_names = bill.invoice_line_ids.filtered(lambda line: line.display_type != "product").mapped("name")
        refund_names = refund.invoice_line_ids.filtered(lambda line: line.display_type != "product").mapped("name")
        self.assertEqual(bill_names, ["General note", "Kept section", "Kept note"])
        self.assertEqual(refund_names, ["General note", "Returned section", "Returned note"])
        self.assertEqual(bill.invoice_line_ids.filtered("quantity").mapped("quantity"), [12.0])
        self.assertEqual(refund.invoice_line_ids.filtered("quantity").mapped("quantity"), [3.0])

    def test_section_with_subsection_stays(self):
        """A section is kept for the products of its subsections."""
        move = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.partner_a.id,
                "invoice_line_ids": [
                    Command.create({"display_type": display_type, "name": name, "quantity": quantity, "sequence": seq})
                    for seq, (display_type, name, quantity) in enumerate(
                        [
                            ("line_section", "Section", 0),
                            ("line_note", "Introduction", 0),
                            ("line_subsection", "Empty subsection", 0),
                            ("product", "Other document", 0),
                            ("line_subsection", "Subsection", 0),
                            ("product", "Kept", 1),
                            ("line_section", "Empty section", 0),
                            ("line_note", "Empty note", 0),
                        ]
                    )
                ],
            }
        )
        move._remove_empty_purchase_lines()
        self.assertEqual(
            move.invoice_line_ids.sorted("sequence").mapped("name"), ["Section", "Introduction", "Subsection", "Kept"]
        )

    def _add_down_payment(self, order, amount):
        """Advance bill of the vendor, added on the order with the standard Add Down Payment."""
        advance = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": order.partner_id.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    Command.create(
                        {"name": "Advance", "quantity": 1, "price_unit": amount, "tax_ids": [Command.set(self.tax.ids)]}
                    )
                ],
            }
        )
        advance.action_post()
        wizard = (
            self.env["bill.to.po.wizard"]
            .with_context(active_model="purchase.bill.line.match", active_ids=[-advance.invoice_line_ids.id])
            .create({"purchase_order_id": order.id, "partner_id": order.partner_id.id})
        )
        wizard.action_add_downpayment()
        return order.order_line.filtered(lambda line: line.is_downpayment and not line.display_type)

    def test_down_payment_is_deducted_from_the_bill(self):
        order = self._create_mixed_order()
        down_payment = self._add_down_payment(order, 400.0)
        self.assertEqual(down_payment.qty_to_invoice, -1.0)
        bill, refund, _action = self._bill_again(order)
        self.assertRecordValues(bill, [{"amount_untaxed": 800.0}])
        self.assertEqual(
            bill.invoice_line_ids.filtered(lambda line: line.display_type == "product").mapped("quantity"), [12.0, -1.0]
        )
        self.assertRecordValues(refund, [{"amount_untaxed": 150.0}])
        self.assertEqual(refund.invoice_line_ids.purchase_line_id, self._order_line(order, self.returned))
        self.assertEqual(down_payment.qty_invoiced, 0.0)

    def test_down_payment_alone_is_not_a_return(self):
        order = self._create_order()
        self._receive(order, {self.kept: 20, self.returned: 10})
        self._add_down_payment(order, 400.0)
        self.assertEqual(order.action_view_invoice()["context"]["default_move_type"], "in_invoice")
        bill, refund, _action = self._bill_again(order)
        self.assertFalse(refund)
        self.assertRecordValues(bill, [{"amount_untaxed": 2100.0}])

    def test_down_payment_above_the_bill_keeps_one_document(self):
        order = self._create_mixed_order()
        self._add_down_payment(order, 1500.0)
        bill, refund, _action = self._bill_again(order)
        self.assertFalse(bill)
        self.assertRecordValues(refund, [{"amount_untaxed": 450.0}])

    def test_orders_billed_together(self):
        """One bill and one credit note for each vendor, with the lines of all its orders."""
        first = self._create_mixed_order()
        second = self._create_mixed_order()
        plain = self._create_order(partner=self.partner_b)
        self._receive(plain, {self.kept: 20, self.returned: 10})
        orders = first | second | plain
        bills, refund, _action = self._bill_again(orders)
        bill = bills.filtered(lambda move: move.partner_id == self.partner_a)
        self.assertEqual(len(bill), 1)
        self.assertEqual(bill.invoice_line_ids.mapped("quantity"), [12.0, 12.0])
        self.assertEqual(len(refund), 1)
        self.assertEqual(refund.invoice_line_ids.mapped("quantity"), [3.0, 3.0])
        for move in bill | refund:
            self.assertEqual(set(move.invoice_origin.split(", ")), {first.name, second.name})
        other_bill = bills - bill
        self.assertRecordValues(other_bill, [{"partner_id": self.partner_b.id, "amount_untaxed": 2500.0}])
        self.assertFalse(orders.order_line.filtered("qty_to_invoice"))

    def test_bill_of_one_order_and_return_of_another(self):
        to_bill = self._create_order()
        self._receive(to_bill, {self.kept: 20, self.returned: 10})
        to_refund = self._create_order()
        picking = self._receive(to_refund, {self.kept: 20, self.returned: 10})
        to_refund.action_create_invoice()
        self._return(picking, self.returned, 3)
        bill, refund, _action = self._bill_again(to_bill | to_refund)
        self.assertEqual(bill.invoice_line_ids.purchase_line_id.order_id, to_bill)
        self.assertRecordValues(bill, [{"invoice_origin": to_bill.name, "amount_untaxed": 2500.0}])
        self.assertEqual(refund.invoice_line_ids.purchase_line_id.order_id, to_refund)
        self.assertRecordValues(refund, [{"invoice_origin": to_refund.name, "amount_untaxed": 150.0}])

    def test_only_return(self):
        order = self._create_order()
        picking = self._receive(order, {self.kept: 20, self.returned: 10})
        order.action_create_invoice()
        self._return(picking, self.returned, 3)
        bill, refund, action = self._bill_again(order)
        self.assertFalse(bill)
        self.assertRecordValues(refund, [{"amount_untaxed": 150.0}])
        self.assertEqual(action["res_id"], refund.id)

    def test_attached_file_keeps_one_document(self):
        order = self._create_mixed_order()
        attachment = self.env["ir.attachment"].create({"name": "bill.txt", "raw": b"bill"})
        previous = order.invoice_ids
        order.action_create_invoice(attachment_ids=attachment.ids)
        self.assertEqual(len(order.invoice_ids - previous), 1)

    def test_purchase_user(self):
        """A purchase user may not delete bill lines, but may create the two documents."""
        user = new_test_user(
            self.env,
            login="split_refund_user",
            groups="purchase.group_purchase_user",
            company_id=self.company.id,
            company_ids=[Command.set(self.company.ids)],
        )
        order = self._create_mixed_order()
        previous = order.invoice_ids
        order.with_user(user).action_create_invoice()
        moves = order.invoice_ids - previous
        self.assertEqual(sorted(moves.mapped("move_type")), ["in_invoice", "in_refund"])
        self.assertEqual(moves.create_uid, user)
