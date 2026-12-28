from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestPosStockBlock(TransactionCase):
    """#4034: the server says what is missing before the payment."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create({"name": "Stock Block Company"})
        cls.env.user.company_ids += cls.company
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.location = cls.warehouse.lot_stock_id
        cls.shelf = cls.env["stock.location"].create({"name": "Shelf", "location_id": cls.location.id})
        cls.other_location = cls.env["stock.location"].create(
            {"name": "Back room", "location_id": cls.warehouse.view_location_id.id}
        )
        cls.config = cls._create_config("Stock Block Register")
        cls.product = cls._create_product("Blocked Product")
        cls.env["stock.quant"]._update_available_quantity(cls.product, cls.location, 3)
        cls.env["stock.quant"]._update_available_quantity(cls.product, cls.shelf, 2)
        cls.env["stock.quant"]._update_available_quantity(cls.product, cls.other_location, 50)
        cls.cashier = new_test_user(
            cls.env,
            "stock_block_cashier",
            groups="base.group_user,point_of_sale.group_pos_user",
            company_id=cls.company.id,
            company_ids=[Command.set(cls.company.ids)],
        )

    @classmethod
    def _create_config(cls, name, **values):
        journal = cls.env["account.journal"].search(
            [("type", "=", "general"), ("company_id", "=", cls.company.id)], limit=1
        ) or cls.env["account.journal"].create(
            {"name": "POS", "code": "SBPOS", "type": "general", "company_id": cls.company.id}
        )
        return cls.env["pos.config"].create(
            {
                "name": name,
                "company_id": cls.company.id,
                "journal_id": journal.id,
                "picking_type_id": cls.warehouse.pos_type_id.id,
                "payment_method_ids": [Command.clear()],
                "stock_block": True,
                **values,
            }
        )

    @classmethod
    def _create_product(cls, name, **values):
        return cls.env["product.product"].create(
            {"name": name, "type": "consu", "is_storable": True, "available_in_pos": True, **values}
        )

    def _line(self, product, qty, **values):
        return {"product_id": product.id, "qty": qty, **values}

    def _check(self, *lines, config=None, user=None):
        # As in a new request: the quantities are computed fields, kept in the cache of the test
        self.env.invalidate_all()
        config = (config or self.config).with_user(user or self.cashier)
        return config.check_pos_stock(list(lines))

    def _pay_order(self, config, product, qty, update_stock_at_closing=True, **values):
        session = config.current_session_id or self.env["pos.session"].create(
            {"config_id": config.id, "user_id": self.env.uid}
        )
        session.update_stock_at_closing = update_stock_at_closing
        return self.env["pos.order"].create(
            {
                "session_id": session.id,
                "company_id": self.company.id,
                "state": "paid",
                "amount_tax": 0,
                "amount_total": 0,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "qty": qty,
                            "price_unit": 0,
                            "price_subtotal": 0,
                            "price_subtotal_incl": 0,
                        }
                    )
                ],
                **values,
            }
        )

    def test_option_is_off_by_default(self):
        config = self.env["pos.config"].new({})
        self.assertFalse(config.stock_block)
        self.config.stock_block = False
        self.assertEqual(self._check(self._line(self.product, 100)), [])

    def test_source_location_with_its_children(self):
        """3 in the source location + 2 on its shelf; the 50 in the back room do not count and
        are not disclosed."""
        self.assertEqual(self._check(self._line(self.product, 5)), [])
        self.assertEqual(
            self._check(self._line(self.product, 6)),
            [
                {
                    "product_id": self.product.id,
                    "name": "Blocked Product",
                    "kits": [],
                    "uom": self.product.uom_id.name,
                    "qty_ordered": 6,
                    "qty_left": 5,
                }
            ],
        )

    def test_same_product_on_several_lines(self):
        line = self._line(self.product, 3)
        self.assertEqual(self._check(line), [])
        shortage = self._check(line, dict(line))
        self.assertEqual((shortage[0]["qty_ordered"], shortage[0]["qty_left"]), (6, 5))

    def test_negative_lines(self):
        empty = self._create_product("Empty Product")
        self.assertEqual(self._check(self._line(empty, -2)), [], "a return never needs stock")
        self.assertEqual(self._check(self._line(self.product, 7), self._line(self.product, -2)), [])

    def test_returns_to_another_location_do_not_give_stock_back(self):
        return_type = self.warehouse.pos_type_id.copy(
            {"name": "Returns", "sequence_code": "RET", "default_location_dest_id": self.other_location.id}
        )
        self.config.picking_type_id.return_picking_type_id = return_type
        shortage = self._check(self._line(self.product, 7), self._line(self.product, -2))
        self.assertEqual(shortage[0]["qty_ordered"], 7)

    def test_products_without_tracked_stock(self):
        consumable = self._create_product("Paper Bag", is_storable=False)
        service = self._create_product("Assembly", type="service", is_storable=False)
        self.assertEqual(self._check(self._line(consumable, 9), self._line(service, 9)), [])

    def test_negative_stock_is_shown_as_nothing_left(self):
        product = self._create_product("Oversold Product")
        self.env["stock.quant"]._update_available_quantity(product, self.location, -4)
        self.assertEqual(self._check(self._line(product, 1))[0]["qty_left"], 0)

    def test_available_subtracts_reservations(self):
        self.env["stock.quant"]._gather(self.product, self.shelf).reserved_quantity = 2
        self.assertEqual(self._check(self._line(self.product, 5)), [], "on hand ignores the reservations")
        self.config.stock_badge_quantity = "available"
        self.assertEqual(self._check(self._line(self.product, 5))[0]["qty_left"], 3)

    def test_stock_updated_at_closing(self):
        """The paid orders without a picking are still in stock in Odoo."""
        other_register = self._create_config("Second Register")
        self._pay_order(other_register, self.product, 4)
        self.assertEqual(self._check(self._line(self.product, 1)), [])
        self.assertEqual(self._check(self._line(self.product, 2))[0]["qty_left"], 1)

    def test_orders_that_do_not_wait_for_the_closing(self):
        self._pay_order(self.config, self.product, 4, state="draft")
        self.assertEqual(self._check(self._line(self.product, 5)), [], "an unpaid order takes nothing")
        self._pay_order(self._create_config("Real time"), self.product, 4, update_stock_at_closing=False)
        self.assertEqual(self._check(self._line(self.product, 5)), [], "its picking already moved the stock")

    def test_pending_orders_of_another_location(self):
        picking_type = self.warehouse.pos_type_id.copy(
            {"name": "Back room", "sequence_code": "BACK", "default_location_src_id": self.other_location.id}
        )
        back_room = self._create_config("Back Room Register", picking_type_id=picking_type.id)
        self._pay_order(back_room, self.product, 4)
        self.assertEqual(self._check(self._line(self.product, 5)), [])
        self.assertEqual(self._check(self._line(self.product, 47), config=back_room)[0]["qty_left"], 46)

    def test_paid_order_is_never_refused(self):
        """The server knows about the payment before the register does (online payment)."""
        method = self.env["pos.payment.method"].create(
            {"name": "Terminal", "type": "bank", "company_id": self.company.id}
        )
        self.config.payment_method_ids = method
        order = self._pay_order(self.config, self.product, 9, update_stock_at_closing=False, state="draft")
        check = self.config.with_user(self.cashier).check_pos_stock
        lines = [self._line(self.product, 9)]
        self.assertTrue(check(lines, order.id))
        payment = self.env["pos.payment"].create(
            {"pos_order_id": order.id, "payment_method_id": method.id, "amount": 1, "payment_status": "pending"}
        )
        self.assertTrue(check(lines, order.id), "nothing is collected yet")
        payment.payment_status = "done"
        self.assertEqual(check(lines, order.id), [])
        payment.unlink()
        self.assertTrue(check(lines, order.id))
        order.state = "paid"
        self.assertEqual(check(lines, order.id), [])

    def test_access(self):
        self.assertFalse(self.cashier.has_group("stock.group_stock_user"))
        self.assertTrue(self._check(self._line(self.product, 6)))
        employee = new_test_user(self.env, "stock_block_employee", groups="base.group_user")
        with self.assertRaises(AccessError):
            self._check(self._line(self.product, 6), user=employee)

    def test_other_company(self):
        company = self.env["res.company"].create({"name": "Neighbour Company"})
        stranger = new_test_user(
            self.env,
            "stock_block_stranger",
            groups="base.group_user,point_of_sale.group_pos_user",
            company_id=company.id,
            company_ids=[Command.set(company.ids)],
        )
        stranger_config = self.config.with_context(allowed_company_ids=company.ids)
        with self.assertRaises(AccessError):
            self._check(self._line(self.product, 6), config=stranger_config, user=stranger)
        foreign = (
            self.env["product.product"]
            .sudo()
            .create({"name": "Foreign Product", "is_storable": True, "company_id": company.id})
        )
        self.assertEqual(self._check(self._line(foreign, 1)), [], "nothing is said about its products")

    def _create_kit(self, component, qty, uom=None, **values):
        kit = self._create_product("Gift Box", **values)
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": kit.product_tmpl_id.id,
                "product_qty": 1,
                "type": "phantom",
                "company_id": self.company.id,
                "bom_line_ids": [
                    Command.create(
                        {
                            "product_id": component.id,
                            "product_qty": qty,
                            "uom_id": (uom or component.uom_id).id,
                        }
                    )
                ],
            }
        )
        return kit

    def test_kit_checks_its_components(self):
        if "mrp.bom" not in self.env:
            self.skipTest("mrp is not installed")
        for is_storable in (True, False):
            with self.subTest(is_storable=is_storable):
                kit = self._create_kit(self.product, 2, is_storable=is_storable)
                self.assertEqual(self._check(self._line(kit, 2)), [])
                self.assertEqual(self._check(self._line(kit, 2), self._line(self.product, 1)), [])
                shortage = self._check(self._line(kit, 2), self._line(self.product, 2))
                self.assertEqual(shortage[0]["product_id"], self.product.id)
                self.assertEqual(shortage[0]["kits"], ["Gift Box"])
                self.assertEqual((shortage[0]["qty_ordered"], shortage[0]["qty_left"]), (6, 5))

    def test_kit_sold_before_the_closing(self):
        if "mrp.bom" not in self.env:
            self.skipTest("mrp is not installed")
        kit = self._create_kit(self.product, 2)
        self._pay_order(self._create_config("Kit Register"), kit, 2)
        self.assertEqual(self._check(self._line(self.product, 1)), [])
        self.assertEqual(self._check(self._line(self.product, 2))[0]["qty_left"], 1)

    def test_kit_component_in_another_unit(self):
        if "mrp.bom" not in self.env:
            self.skipTest("mrp is not installed")
        kit = self._create_kit(self.product, 1, uom=self.env.ref("uom.product_uom_dozen"))
        shortage = self._check(self._line(kit, 1))
        self.assertEqual((shortage[0]["qty_ordered"], shortage[0]["qty_left"]), (12, 5))
        self.env["stock.quant"]._update_available_quantity(self.product, self.location, 7)
        self.assertEqual(self._check(self._line(kit, 1)), [])

    def test_settled_sales_order_uses_its_own_reservation(self):
        if "sale_order_line_id" not in self.env["pos.order.line"]._fields:
            self.skipTest("pos_sale is not installed")
        self.config.stock_badge_quantity = "available"
        partner = self.env["res.partner"].create({"name": "Settled Customer"})
        orders = self.env["sale.order"].create(
            [
                {
                    "partner_id": partner.id,
                    "company_id": self.company.id,
                    "warehouse_id": self.warehouse.id,
                    "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": qty})],
                }
                for qty in (3, 1)
            ]
        )
        orders.action_confirm()
        orders.picking_ids.action_assign()
        self.assertEqual(sum(orders.picking_ids.move_ids.mapped("quantity")), 4)
        self.assertEqual(self._check(self._line(self.product, 3))[0]["qty_left"], 1)
        settled = self._line(self.product, 3, sale_order_line_id=orders[0].order_line.id)
        self.assertEqual(self._check(settled), [])
        self.assertEqual(self._check(dict(settled, qty=5))[0]["qty_left"], 4)

    def test_repair_lines_are_not_checked(self):
        if "is_repair_line" not in self.env.get("sale.order.line", self.env["pos.config"])._fields:
            self.skipTest("pos_repair is not installed")
        part = self._create_product("Repair Part")
        repair = self.env["repair.order"].create(
            {
                "product_id": self.product.id,
                "company_id": self.company.id,
                "picking_type_id": self.warehouse.repair_type_id.id,
                "partner_id": self.env["res.partner"].create({"name": "Repair Customer"}).id,
                "move_ids": [Command.create({"product_id": part.id, "product_uom_qty": 1, "repair_line_type": "add"})],
            }
        )
        repair.action_create_sale_order()
        sale_line = repair.sale_order_id.order_line.filtered(lambda line: line.product_id == part)
        self.assertTrue(sale_line.is_repair_line)
        self.assertTrue(self._check(self._line(part, 1)))
        self.assertEqual(self._check(self._line(part, 1, sale_order_line_id=sale_line.id)), [])


@tagged("post_install", "-at_install")
class TestPosStockBlockUi(TestPointOfSaleHttpCommon):
    def setUp(self):
        super().setUp()
        # the tours change the stock in the middle of the sale
        self.pos_user.group_ids += self.env.ref("stock.group_stock_manager")
        self.main_pos_config.write(
            {
                "stock_block": True,
                "auto_validate_electronic_payment": False,
                "use_fast_payment": True,
                "fast_payment_method_ids": [Command.set(self.bank_payment_method.ids)],
            }
        )
        self.product = self.env["product.product"].create(
            {
                "name": "Blocked POS Product",
                "is_storable": True,
                "available_in_pos": True,
                "list_price": 10.0,
                "taxes_id": [Command.clear()],
            }
        )
        self.location = self.main_pos_config.picking_type_id.default_location_src_id
        self.env["stock.quant"]._update_available_quantity(self.product, self.location, 3)
        self.main_pos_config.with_user(self.pos_user).open_ui()

    def _stock(self):
        self.env.invalidate_all()
        return self.product.with_context(location=self.location.id).qty_available

    def test_payment_is_refused(self):
        self.start_pos_tour("deltatech_pos_stock_block")
        self.assertEqual(self._stock(), 0)

    def test_fast_payment_is_refused(self):
        self.start_pos_tour("deltatech_pos_stock_block_fast_payment")
        self.assertEqual(self._stock(), 0)

    def test_terminal_payment(self):
        """Refused before the terminal charges the card, never after."""
        self.start_pos_tour("deltatech_pos_stock_block_terminal")
        self.assertEqual(self._stock(), -3)

    def test_offline_sale_goes_on(self):
        self.start_pos_tour("deltatech_pos_stock_block_offline")
        self.assertEqual(self._stock(), -1)

    def test_option_off(self):
        self.main_pos_config.stock_block = False
        self.start_pos_tour("deltatech_pos_stock_block_off")
        self.assertEqual(self._stock(), -1)
