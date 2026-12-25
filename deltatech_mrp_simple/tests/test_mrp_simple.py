# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form
from odoo.tests.common import TransactionCase


class TestMRPSimple(TransactionCase):
    def setUp(self):
        super().setUp()
        self.partner_a = self.env["res.partner"].create({"name": "Test"})

        seller_ids = [(0, 0, {"partner_id": self.partner_a.id})]
        self.product_a = self.env["product.product"].create(
            {
                "name": "Test A",
                "type": "consu",
                "is_storable": True,
                "standard_price": 100,
                "list_price": 150,
                "seller_ids": seller_ids,
            }
        )
        self.product_b = self.env["product.product"].create(
            {
                "name": "Test B",
                "type": "consu",
                "is_storable": True,
                "standard_price": 70,
                "list_price": 150,
                "seller_ids": seller_ids,
            }
        )
        self.stock_location = self.env.ref("stock.stock_location_stock")
        # inv_line_a = {
        #     "product_id": self.product_a.id,
        #     "product_qty": 10000,
        #     "location_id": self.stock_location.id,
        # }
        # inv_line_b = {
        #     "product_id": self.product_b.id,
        #     "product_qty": 10000,
        #     "location_id": self.stock_location.id,
        # }

        warehouse_id = self.stock_location.warehouse_id
        company_id = warehouse_id.company_id
        domain = [("usage", "=", "production"), ("company_id", "=", company_id.id)]
        self.location_production = self.env["stock.location"].search(domain, limit=1)

        self.picking_type_consume = self.env["stock.picking.type"].create(
            {
                "name": "Consume",
                "code": "internal",
                "sequence_code": "__test_c__",
                "default_location_src_id": self.stock_location.id,
                "default_location_dest_id": self.location_production.id,
                "warehouse_id": warehouse_id.id,
                "company_id": company_id.id,
            }
        )

        self.picking_type_receipt_production = self.env["stock.picking.type"].create(
            {
                "name": "Production",
                "code": "internal",
                "sequence_code": "__test_p__",
                "default_location_src_id": self.location_production.id,
                "default_location_dest_id": self.stock_location.id,
                "warehouse_id": warehouse_id.id,
                "company_id": company_id.id,
            }
        )
        self.env["stock.quant"]._update_available_quantity(self.product_a, self.stock_location, 1000)
        self.env["stock.quant"]._update_available_quantity(self.product_b, self.stock_location, 1000)

        self.partner = self.env["res.partner"].create({"name": "Test"})

        # inventory = self.env["stock.inventory"].create(
        #     {
        #         "name": "Inv. product",
        #         "line_ids": [
        #             (0, 0, inv_line_a),
        #             (0, 0, inv_line_b),
        #         ],
        #     }
        # )
        # inventory.action_start()
        # inventory.action_validate()

    def test_sale_mrp_simple(self):
        mrp = Form(self.env["mrp.simple"])
        mrp.picking_type_consume = self.picking_type_consume
        mrp.picking_type_receipt_production = self.picking_type_receipt_production
        with mrp.product_in_ids.new() as line:
            line.product_id = self.product_a
            line.quantity = 2
            line.price_unit = self.product_a.standard_price
            line.uom_id = self.product_a.uom_id
        with mrp.product_out_ids.new() as line:
            line.product_id = self.product_b
            line.quantity = 1

        mrp.validation_consume = True
        mrp.auto_create_sale = True
        mrp.final_product_name = "Test Finish Product"
        mrp.final_product_category = self.env.ref("product.product_category_goods")
        mrp.final_product_uom_id = self.env.ref("uom.product_uom_unit")
        mrp.partner_id = self.partner

        mrp = mrp.save()

        mrp.create_final_product()
        mrp.do_transfer()

        mrp.create_sale()
        mrp.sale_order_id.action_confirm()
        mrp.sale_order_id.action_view_mrp()

    def _new_mrp(self, price_unit=100):
        mrp = Form(self.env["mrp.simple"])
        mrp.picking_type_consume = self.picking_type_consume
        mrp.picking_type_receipt_production = self.picking_type_receipt_production
        with mrp.product_in_ids.new() as line:
            line.product_id = self.product_a
            line.quantity = 2
            line.price_unit = price_unit
        with mrp.product_out_ids.new() as line:
            line.product_id = self.product_b
            line.quantity = 3
        return mrp.save()

    def test_mrp_simple_moves(self):
        mrp = self._new_mrp()
        mrp.validation_consume = True
        qty_a = self.product_a.qty_available
        qty_b = self.product_b.qty_available
        mrp.do_transfer()
        self.assertEqual(mrp.state, "done")
        self.assertEqual(mrp.consume_id.state, "done")
        self.assertEqual(mrp.receipt_id.state, "done")
        self.assertEqual(mrp.consume_id.move_ids.uom_id, self.product_b.uom_id)
        self.assertEqual(mrp.receipt_id.move_ids.uom_id, self.product_a.uom_id)
        self.assertEqual(self.product_a.qty_available, qty_a + 2)
        self.assertEqual(self.product_b.qty_available, qty_b - 3)
        self.assertEqual(mrp.open_consume()["res_id"], mrp.consume_id.id)
        self.assertEqual(mrp.open_receipt()["res_id"], mrp.receipt_id.id)

    def test_mrp_simple_zero_cost(self):
        mrp = self._new_mrp(price_unit=0)
        with self.assertRaises(UserError):
            mrp.do_transfer()
        self.env["ir.config_parameter"].sudo().set_bool("deltatech_mrp_simple.allow_zero_cost", True)
        mrp = self._new_mrp(price_unit=0)
        mrp.do_transfer()
        self.assertEqual(mrp.state, "done")

    def test_mrp_simple_recompute_price(self):
        mrp = self._new_mrp(price_unit=1)
        mrp.compute_finit_price()
        self.assertAlmostEqual(mrp.product_in_ids.price_unit, 3 * 70 / 2)

    def test_add_multi_lines(self):
        mrp = self._new_mrp()
        action = mrp.add_multiple_lines()
        wizard = self.env["add.multi.mrp.lines"].browse(action["res_id"])
        wizard.qty = 4
        wizard.product_lines = [Command.create({"product_ids": [Command.set(self.product_a.ids)]})]
        wizard.add_products()
        line = mrp.product_out_ids.filtered(lambda line: line.product_id == self.product_a)
        self.assertEqual(line.quantity, 4)
        self.assertEqual(line.price_unit, self.product_a.standard_price)

    def test_sale_existing_final_product(self):
        mrp = self._new_mrp()
        mrp.auto_create_sale = True
        mrp.partner_id = self.partner
        mrp.final_product_id = self.product_a
        mrp.final_product_name = "Custom description"
        mrp.final_product_qty = 1
        mrp.do_transfer()
        sale_line = mrp.sale_order_id.order_line
        self.assertEqual(sale_line.product_id, self.product_a)
        self.assertEqual(sale_line.name, "Custom description")
        self.assertEqual(mrp.sale_order_id.simple_mrp_count, 1)

    def _simple(self, received, consumed_value=100.0):
        """received: list of (product, quantity); one consumed line worth consumed_value"""
        return self.env["mrp.simple"].create(
            {
                "picking_type_consume": self.picking_type_consume.id,
                "picking_type_receipt_production": self.picking_type_receipt_production.id,
                "product_in_ids": [
                    Command.create({"product_id": product.id, "quantity": qty, "uom_id": product.uom_id.id})
                    for product, qty in received
                ],
                "product_out_ids": [
                    Command.create(
                        {
                            "product_id": self.product_b.id,
                            "quantity": 1,
                            "price_unit": consumed_value,
                            "uom_id": self.product_b.uom_id.id,
                        }
                    )
                ],
            }
        )

    def test_cost_split_over_several_received_products(self):
        """SIMPLE-001: the consumed cost is allocated once, not to every received product"""
        mrp = self._simple([(self.product_a, 2), (self.product_b, 3)])
        mrp.compute_finit_price()
        line_a, line_b = mrp.product_in_ids
        # prices are rounded to the "Product Price" precision
        self.assertAlmostEqual(sum(mrp.product_in_ids.mapped("value")), 100.0, delta=0.01)
        # standard values 2 x 100 = 200 and 3 x 70 = 210
        self.assertAlmostEqual(line_a.value, 100.0 * 200 / 410, delta=0.01)
        self.assertAlmostEqual(line_b.value, 100.0 * 210 / 410, delta=0.01)

    def test_cost_split_by_quantity_without_standard_price(self):
        product_c = self.env["product.product"].create({"name": "Test C", "is_storable": True})
        product_d = self.env["product.product"].create({"name": "Test D", "is_storable": True})
        mrp = self._simple([(product_c, 1), (product_d, 3), (self.product_a, 0)])
        mrp.compute_finit_price()
        line_c, line_d, line_zero = mrp.product_in_ids
        self.assertAlmostEqual(line_c.value, 25.0)
        self.assertAlmostEqual(line_d.value, 75.0)
        self.assertEqual(line_zero.price_unit, 0.0)

    def test_single_received_product_keeps_whole_cost(self):
        mrp = self._simple([(self.product_a, 4)])
        mrp.compute_finit_price()
        self.assertAlmostEqual(mrp.product_in_ids.price_unit, 25.0)

    def test_confirm_only_once(self):
        """SIMPLE-002: a second confirmation does not move the stock again"""
        mrp = self._simple([(self.product_a, 2)])
        mrp.compute_finit_price()
        mrp.do_transfer()
        self.assertEqual(mrp.state, "done")
        consume, receipt = mrp.consume_id, mrp.receipt_id
        pickings = self.env["stock.picking"].search_count([])
        with self.assertRaises(UserError):
            mrp.do_transfer()
        self.assertEqual(self.env["stock.picking"].search_count([]), pickings)
        self.assertEqual((mrp.consume_id, mrp.receipt_id), (consume, receipt))

    def _avco_product(self, standard_price=100):
        category = self.env["product.category"].create({"name": "AVCO", "property_cost_method": "average"})
        return self.env["product.product"].create(
            {"name": "Test Result", "is_storable": True, "categ_id": category.id, "standard_price": standard_price}
        )

    def test_receipt_valued_at_consumed_cost(self):
        """SIMPLE-003: the received product enters stock at the consumed cost, not at its own cost"""
        product = self._avco_product()
        # one Test B consumed, standard price 70
        mrp = self._simple([(product, 2)], consumed_value=70.0)
        mrp.compute_finit_price()
        self.assertAlmostEqual(mrp.product_in_ids.price_unit, 35.0)
        mrp.validation_consume = True
        mrp.do_transfer()
        self.assertEqual(mrp.receipt_id.state, "done")
        # in Odoo 20 the value of an outgoing move is negative
        self.assertAlmostEqual(mrp.consume_id.move_ids.value, -70.0)
        self.assertAlmostEqual(mrp.receipt_id.move_ids.value, 70.0)
        # the average cost follows the value of the receipt
        self.assertAlmostEqual(product.standard_price, 35.0)

    def test_merged_receipt_lines_keep_weighted_price(self):
        """Two received lines of the same product make one move, valued at their weighted price"""
        product = self._avco_product()
        mrp = self._simple([(product, 1), (product, 3)], consumed_value=180.0)
        line_1, line_3 = mrp.product_in_ids
        line_1.price_unit, line_3.price_unit = 30.0, 50.0
        mrp.do_transfer()
        move = mrp.receipt_id.move_ids
        self.assertEqual(len(move), 1)
        self.assertAlmostEqual(move.product_uom_qty, 4.0)
        self.assertAlmostEqual(move.price_unit, 45.0)
        self.assertAlmostEqual(move.value, 180.0)

    def _simple_uom(self, product, qty, uom, price_unit=None, validation_consume=True):
        """One consumed line of `product`, `qty` in `uom`, and one received line"""
        out = {"product_id": product.id, "quantity": qty, "uom_id": uom.id}
        if price_unit is not None:
            out["price_unit"] = price_unit
        return self.env["mrp.simple"].create(
            {
                "picking_type_consume": self.picking_type_consume.id,
                "picking_type_receipt_production": self.picking_type_receipt_production.id,
                "validation_consume": validation_consume,
                "product_in_ids": [
                    (0, 0, {"product_id": self.product_a.id, "quantity": 1, "uom_id": self.product_a.uom_id.id})
                ],
                "product_out_ids": [(0, 0, out)],
            }
        )

    def test_transfer_quantity_in_alternative_uom(self):
        """SIMPLE-004: 2 dozens are consumed and received as 24 units, not 288"""
        dozen = self.env.ref("uom.product_uom_dozen")
        mrp = self._simple_uom(self.product_b, 2, dozen, price_unit=70.0)
        mrp.product_in_ids.write({"quantity": 2, "uom_id": dozen.id, "price_unit": 10.0})
        before_b = self.product_b.qty_available
        before_a = self.product_a.qty_available
        mrp.do_transfer()
        self.assertEqual(mrp.state, "done")
        self.assertEqual(mrp.consume_id.state, "done")
        self.assertEqual(mrp.receipt_id.state, "done")
        self.assertAlmostEqual(self.product_b.qty_available, before_b - 24)
        self.assertAlmostEqual(self.product_a.qty_available, before_a + 24)
        self.assertEqual(mrp.consume_id.move_ids.move_line_ids.uom_id, dozen)
        self.assertAlmostEqual(mrp.consume_id.move_ids.move_line_ids.quantity, 2)

    def test_transfer_quantity_in_fractional_uom(self):
        """SIMPLE-004: a unit smaller than the product unit keeps the fractional quantity"""
        dozen = self.env.ref("uom.product_uom_dozen")
        self.product_b.uom_id = dozen
        unit = self.env.ref("uom.product_uom_unit")
        mrp = self._simple_uom(self.product_b, 6, unit, price_unit=70.0)
        mrp.product_in_ids.price_unit = 10.0
        before = self.product_b.qty_available
        mrp.do_transfer()
        self.assertEqual(mrp.consume_id.state, "done")
        self.assertAlmostEqual(self.product_b.qty_available, before - 0.5)

    def test_backorder_dialog_stops_the_production(self):
        """SIMPLE-005: with a partial reservation and backorder 'ask' the receipt waits for the decision"""
        self.picking_type_consume.create_backorder = "ask"
        product_c = self.env["product.product"].create(
            {"name": "Test C", "type": "consu", "is_storable": True, "standard_price": 10}
        )
        self.env["stock.quant"]._update_available_quantity(product_c, self.stock_location, 4)
        mrp = self._simple_uom(product_c, 10, product_c.uom_id, price_unit=10.0)
        mrp.product_in_ids.price_unit = 10.0
        before_a = self.product_a.qty_available
        action = mrp.do_transfer()
        self.assertIsInstance(action, dict)
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")
        self.assertEqual(mrp.state, "draft")
        self.assertNotEqual(mrp.consume_id.state, "done")
        self.assertNotEqual(mrp.receipt_id.state, "done")
        self.assertAlmostEqual(self.product_a.qty_available, before_a)
        # the user decides on the backorder, then confirms again without duplicating the pickings
        consume, receipt = mrp.consume_id, mrp.receipt_id
        wizard = Form.from_action(self.env, action).save()
        wizard.process()
        self.assertEqual(consume.state, "done")
        mrp.do_transfer()
        self.assertEqual(mrp.state, "done")
        self.assertEqual((mrp.consume_id, mrp.receipt_id), (consume, receipt))
        self.assertEqual(receipt.state, "done")
        self.assertAlmostEqual(self.product_a.qty_available, before_a + 1)
        with self.assertRaises(UserError):
            mrp.do_transfer()

    def test_costs_in_alternative_uom(self):
        """SIMPLE-006: 2 dozens of a component at 10 per unit cost 240"""
        dozen = self.env.ref("uom.product_uom_dozen")
        self.product_b.write({"standard_price": 10.0, "list_price": 15.0})
        mrp = self._simple_uom(self.product_b, 2, dozen, price_unit=10.0)
        line = mrp.product_out_ids
        self.assertAlmostEqual(line.value, 240.0)
        mrp.final_product_qty = 1
        self.assertEqual(mrp.get_final_product_prices(), (240.0, 360.0))
        mrp.compute_finit_price()
        self.assertAlmostEqual(mrp.product_in_ids.value, 240.0)
        # the onchange of the received line uses the same convention
        mrp.product_in_ids.compute_finit_price()
        self.assertAlmostEqual(mrp.product_in_ids.value, 240.0)
        # the consume move is valued at the cost per dozen
        mrp.do_transfer()
        self.assertAlmostEqual(mrp.consume_id.move_ids.price_unit, 120.0)

    def test_view_mrp_without_simple_production(self):
        """SIMPLE-007: no UnboundLocalError when the production no longer exists."""
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        with self.assertRaises(UserError):
            order.action_view_mrp()
