# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import datetime

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged

from .common import StockChannelCommon


@tagged("post_install", "-at_install")
class TestStockChannel(StockChannelCommon):
    # Reservation

    def test_reserve_in_the_order_of_the_locations(self):
        self._set_stock(self.shelf_a, 10)
        self._set_stock(self.shelf_b, 4)
        order = self._create_order(6, self.online)
        order.action_confirm()
        picking = order.picking_ids
        self.assertEqual(picking.stock_channel_id, self.online)
        self.assertEqual(self._reserved(picking), {self.shelf_b: 4, self.shelf_a: 2})
        self.assertEqual(picking.state, "assigned")

    def test_reserve_only_from_the_channel(self):
        self._set_stock(self.stock, 10)
        self._set_stock(self.shelf_a, 2)
        order = self._create_order(6, self.online)
        order.action_confirm()
        self.assertEqual(self._reserved(order.picking_ids), {self.shelf_a: 2})
        self.assertEqual(order.picking_ids.move_ids.state, "partially_available")

    def test_reserve_the_rest_later(self):
        self._set_stock(self.shelf_a, 2)
        order = self._create_order(6, self.online)
        order.action_confirm()
        self._set_stock(self.shelf_b, 1)
        self._set_stock(self.shelf_a, 5)
        order.picking_ids.action_assign()
        self.assertEqual(self._reserved(order.picking_ids), {self.shelf_a: 5, self.shelf_b: 1})

    def test_exclusive_location(self):
        self._set_stock(self.shop_front, 10)
        self._set_stock(self.shelf_a, 1)
        without = self._create_order(3)
        without.action_confirm()
        self.assertEqual(self._reserved(without.picking_ids), {self.shelf_a: 1})
        other = self._create_order(3, self.online)
        other.action_confirm()
        self.assertFalse(other.picking_ids.move_line_ids)
        own = self._create_order(3, self.retail)
        own.action_confirm()
        self.assertEqual(self._reserved(own.picking_ids), {self.shop_front: 3})

    def test_exclusive_inside_a_location_of_the_channel(self):
        """The whole warehouse as a channel does not take the shelf of the shop."""
        whole = self._create_channel("Whole warehouse", (self.stock, False))
        self._set_stock(self.shop_front, 10)
        self._set_stock(self.shelf_a, 1)
        order = self._create_order(3, whole)
        order.action_confirm()
        self.assertEqual(self._reserved(order.picking_ids), {self.shelf_a: 1})
        self.assertEqual(whole and self.product._channel_free_qty(whole)[self.product.id], 0)

    def test_location_and_its_parent(self):
        """The shelf first, then the rest of the warehouse, without counting the shelf twice."""
        channel = self._create_channel("Shelf first", (self.shelf_a, False), (self.stock, False))
        self._set_stock(self.shelf_a, 2)
        self._set_stock(self.shelf_b, 2)
        self.assertEqual(self.product._channel_free_qty(channel)[self.product.id], 4)
        order = self._create_order(5, channel)
        order.action_confirm()
        self.assertEqual(self._reserved(order.picking_ids), {self.shelf_a: 2, self.shelf_b: 2})

    def test_archived_channel_does_not_protect(self):
        self._set_stock(self.shop, 5)
        self.retail.active = False
        order = self._create_order(3)
        order.action_confirm()
        self.assertEqual(self._reserved(order.picking_ids), {self.shop: 3})

    def test_transfer_from_the_exclusive_location(self):
        """Who takes the stock directly from the shelf of the channel is not stopped."""
        self._set_stock(self.shop_front, 5)
        for source in (self.shop, self.shop_front):
            picking = self.env["stock.picking"].create(
                {
                    "picking_type_id": self.warehouse.int_type_id.id,
                    "location_id": source.id,
                    "location_dest_id": self.shelf_a.id,
                    "move_ids": [
                        (
                            0,
                            0,
                            {
                                "product_id": self.product.id,
                                "product_uom_qty": 2,
                                "location_id": source.id,
                                "location_dest_id": self.shelf_a.id,
                            },
                        )
                    ],
                }
            )
            picking.action_confirm()
            picking.action_assign()
            self.assertEqual(self._reserved(picking), {self.shop_front: 2})

    def test_fifo_inside_each_location(self):
        self.product.categ_id = self.env["product.category"].create(
            {"name": "FIFO", "removal_strategy_id": self.env.ref("stock.removal_fifo").id}
        )
        self.product.tracking = "lot"
        lots = self.env["stock.lot"].create(
            [{"name": name, "product_id": self.product.id} for name in ("new", "old", "oldest elsewhere")]
        )
        self._set_stock(self.shelf_b, 5, lot_id=lots[0], in_date=datetime(2026, 6, 1))
        self._set_stock(self.shelf_b, 5, lot_id=lots[1], in_date=datetime(2026, 2, 1))
        self._set_stock(self.shelf_a, 5, lot_id=lots[2], in_date=datetime(2026, 1, 1))
        order = self._create_order(6, self.online)
        order.action_confirm()
        reserved = {line.lot_id: line.quantity for line in order.picking_ids.move_line_ids}
        self.assertEqual(reserved, {lots[1]: 5, lots[0]: 1})

    # Channel of the order

    def test_channel_from_the_customer_then_the_team(self):
        team = self.env["crm.team"].create({"name": "Marketplace", "stock_channel_id": self.online.id})
        order = self._create_order(1, team_id=team.id)
        self.assertEqual(order.stock_channel_id, self.online)
        self.partner.stock_channel_id = self.retail
        order = self._create_order(1, team_id=team.id)
        self.assertEqual(order.stock_channel_id, self.retail)
        contact = self.env["res.partner"].create({"name": "Contact", "parent_id": self.partner.id})
        order = self._create_order(1, partner_id=contact.id, team_id=team.id)
        self.assertEqual(order.stock_channel_id, self.retail)
        order = self._create_order(1, stock_channel_id=False, team_id=team.id)
        self.assertFalse(order.stock_channel_id)

    def test_channel_of_a_confirmed_order(self):
        team = self.env["crm.team"].create({"name": "Marketplace", "stock_channel_id": self.retail.id})
        order = self._create_order(1, self.online)
        order.action_confirm()
        with self.assertRaises(UserError):
            order.stock_channel_id = self.retail
        with self.assertRaises(UserError):
            order.stock_channel_id = False
        order.write({"stock_channel_id": self.online.id, "client_order_ref": "X"})
        order.team_id = team
        self.assertEqual(order.stock_channel_id, self.online)

    def test_multi_step_delivery(self):
        self.warehouse.delivery_steps = "pick_pack_ship"
        self._set_stock(self.shelf_a, 5)
        self._set_stock(self.stock, 5)
        order = self._create_order(5, self.online)
        order.action_confirm()
        picking = order.picking_ids
        self.assertEqual(self._reserved(picking), {self.shelf_a: 5})
        for _step in range(3):
            self.assertEqual(picking.stock_channel_id, self.online)
            self.assertEqual(picking.state, "assigned")
            picking.move_ids.picked = True
            picking.button_validate()
            picking = order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))
        self.assertFalse(picking)
        self.assertEqual(order.order_line.qty_delivered, 5)

    def test_backorder_and_quantity_change_keep_the_channel(self):
        self._set_stock(self.shelf_a, 3)
        self._set_stock(self.stock, 9)
        order = self._create_order(5, self.online)
        order.action_confirm()
        order.order_line.product_uom_qty = 6
        self.assertEqual(len(order.picking_ids.move_ids), 1)
        picking = order.picking_ids
        picking.move_ids.picked = True
        self.env["stock.backorder.confirmation"].with_context(button_validate_picking_ids=picking.ids).create(
            {"pick_ids": [(4, picking.id)]}
        ).process()
        backorder = picking.backorder_ids
        self.assertEqual(backorder.stock_channel_id, self.online)
        self.assertEqual(backorder.move_ids.product_uom_qty, 3)
        self.assertFalse(backorder.move_line_ids)

    # Free stock

    def test_free_quantity(self):
        self._set_stock(self.shelf_a, 5)
        self._set_stock(self.stock, 7)
        self._create_order(2, self.online).action_confirm()
        self.assertEqual(self.product._channel_free_qty(self.online)[self.product.id], 3)
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.warehouse.int_type_id.id,
                "location_id": self.stock.id,
                "location_dest_id": self.shelf_b.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 4,
                            "location_id": self.stock.id,
                            "location_dest_id": self.shelf_b.id,
                        },
                    )
                ],
            }
        )
        self.assertEqual(self.product._channel_free_qty(self.online)[self.product.id], 3)
        picking.action_confirm()
        picking.action_assign()
        # What moves between the locations of the channel stays free, what comes from outside is added.
        outside = sum(picking.move_line_ids.filtered(lambda ml: ml.location_id == self.stock).mapped("quantity"))
        self.assertTrue(0 < outside < 4)
        self.assertEqual(self.product._channel_free_qty(self.online)[self.product.id], 3 + outside)

    def test_shortage_on_the_quotation(self):
        self._set_stock(self.shelf_a, 24)
        self._set_stock(self.stock, 100)
        with Form(self.env["sale.order"].with_user(self.user)) as form:
            form.partner_id = self.partner
            form.warehouse_id = self.warehouse
            form.stock_channel_id = self.online
            with form.order_line.new() as line:
                line.product_id = self.product
                line.product_uom_qty = 20
                self.assertEqual(line.stock_channel_free_qty, 24)
                self.assertFalse(line.stock_channel_short)
            self.assertFalse(form.stock_channel_shortage)
            with form.order_line.edit(0) as line:
                line.product_uom_qty = 30
                self.assertTrue(line.stock_channel_short)
            self.assertIn("Channel product", form.stock_channel_shortage)
        order = form.record
        order.order_line.write({"product_uom_id": self.env.ref("uom.product_uom_dozen").id, "product_uom_qty": 2})
        self.assertEqual(order.order_line.stock_channel_free_qty, 2)
        self.assertFalse(order.stock_channel_shortage)

    def test_sell_only_the_channel_stock(self):
        self._set_stock(self.shelf_a, 5)
        self._set_stock(self.stock, 50)
        order = self._create_order(3, self.online)
        order.order_line.copy({"order_id": order.id})
        self.assertIn("6", order.stock_channel_shortage)
        self.online.block_sale = True
        with self.assertRaises(UserError):
            order.action_confirm()
        self.assertEqual(order.state, "draft")
        order.order_line[0].product_uom_qty = 2
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_products_without_stock_are_ignored(self):
        service = self.env["product.product"].create({"name": "Service", "type": "service"})
        self.online.block_sale = True
        order = self._create_order(3, self.online, service)
        self.assertFalse(order.stock_channel_shortage)
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    # Lock of the reservation

    def _reserved_order(self, channel):
        self._set_stock(self.shelf_a, 5)
        order = self._create_order(2, channel)
        order.action_confirm()
        return order.picking_ids

    def test_lock_the_transfers_of_a_channel(self):
        with_channel = self._reserved_order(self.online)
        without = self._reserved_order(self.env["stock.channel"])
        with_channel.with_user(self.user).do_unreserve()
        self.assertFalse(with_channel.move_line_ids)
        with_channel.action_assign()

        self.env.company.stock_reservation_lock = "channel"
        with self.assertRaises(UserError):
            with_channel.with_user(self.user).do_unreserve()
        report = self.env["stock.forecasted_product_product"].with_user(self.user)
        with self.assertRaises(UserError):
            report.action_unreserve_linked_picks(with_channel.move_ids.id)
        self.assertTrue(with_channel.move_line_ids)
        without.with_user(self.user).do_unreserve()
        self.assertFalse(without.move_line_ids)

    def test_lock_all_and_the_administrator(self):
        self.env.company.stock_reservation_lock = "all"
        picking = self._reserved_order(self.env["stock.channel"])
        with self.assertRaises(UserError):
            picking.with_user(self.user).do_unreserve()
        self.user.group_ids += self.env.ref("deltatech_stock_channel.group_reservation_manager")
        picking.with_user(self.user).do_unreserve()
        self.assertFalse(picking.move_line_ids)
        self.assertIn(self.user.name, picking.message_ids[0].body)

    def test_lock_does_not_stop_the_cancellation(self):
        self.env.company.stock_reservation_lock = "all"
        picking = self._reserved_order(self.online)
        picking.with_user(self.user).action_cancel()
        self.assertEqual(picking.state, "cancel")

    def test_lock_keeps_the_reservation_at_the_manual_split(self):
        self.warehouse.out_type_id.reservation_method = "manual"
        for lock in ("none", "all"):
            self.env.company.stock_reservation_lock = lock
            picking = self._reserved_order(self.online)
            picking.action_assign()
            other = self.env["product.product"].create({"name": "Other", "is_storable": True})
            move = picking.move_ids.copy({"product_id": other.id, "picking_id": picking.id})
            picking.with_user(self.user)._create_backorder(backorder_moves=move, from_manual_backorder=True)
            self.assertNotEqual(move.picking_id, picking)
            self.assertEqual(bool(picking.move_line_ids), lock == "all")

    def test_access(self):
        channel = self.online.with_user(self.user)
        self.assertEqual(channel.line_ids.location_id, self.shelf_a | self.shelf_b)
        with self.assertRaises(AccessError):
            channel.name = "X"
