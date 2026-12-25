# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestDeliveryServerActions(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test"})
        cls.product = cls.env["product.product"].create({"name": "Test A", "is_storable": True})
        cls.stock_user = new_test_user(
            cls.env, login="ds_stock", groups="sales_team.group_sale_salesman_all_leads,stock.group_stock_user"
        )
        cls.sale_user = new_test_user(cls.env, login="ds_sale", groups="sales_team.group_sale_salesman_all_leads")
        cls.postpone = cls.env.ref("deltatech_delivery_status.action_postpone_delivery")
        cls.release = cls.env.ref("deltatech_delivery_status.action_release_delivery")

    def _order(self, confirm=True):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 1})],
            }
        )
        if confirm:
            order.action_confirm()
        return order

    def _run(self, action, orders, user):
        context = {"active_model": "sale.order", "active_ids": orders.ids, "active_id": orders[:1].id}
        return action.with_user(user).with_context(**context).run()

    def _hold(self, orders):
        """Postpone on the transfers, without the Postpone action: a module extending it
        (e.g. a review bridge) would ask for an approval before releasing."""
        orders.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")).write({"postponed": True})

    def test_actions_process_all_selected_orders(self):
        orders = self._order() | self._order() | self._order()
        self._hold(orders)

        self._run(self.release, orders, self.stock_user)
        self.assertEqual(orders.mapped("postponed_delivery"), [False, False, False])

        self._run(self.postpone, orders, self.stock_user)
        self.assertEqual(orders.mapped("postponed_delivery"), [True, True, True])

    def test_actions_on_mixed_selection(self):
        # the first order has no delivery: it must not stop the processing of the others
        quotation = self._order(confirm=False)
        done = self._order()
        done.picking_ids.move_ids.write({"quantity": 1, "picked": True})
        done.picking_ids._action_done()
        postponed = self._order()
        self._hold(postponed)
        waiting = self._order()
        orders = quotation + done + postponed + waiting

        self._run(self.release, orders, self.stock_user)
        self.assertEqual(orders.mapped("postponed_delivery"), [False, False, False, False])

        self._run(self.postpone, orders, self.stock_user)
        self.assertEqual(orders.mapped("postponed_delivery"), [False, False, True, True])
        self.assertEqual(done.picking_ids.state, "done")

    def test_actions_require_stock_user(self):
        order = self._order()
        bound_to = self.env["ir.actions.actions"]
        for action in self.postpone | self.release:
            with self.assertRaises(AccessError):
                self._run(action, order, self.sale_user)
            for user, visible in ((self.sale_user, False), (self.stock_user, True)):
                bindings = bound_to.with_user(user).get_bindings("sale.order").get("action", [])
                self.assertEqual(action.id in [binding["id"] for binding in bindings], visible)
        self.assertFalse(order.postponed_delivery)
