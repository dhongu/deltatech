# © 2026 Deltatech
# See README.rst file on addons root folder for license details

import importlib.util

from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase
from odoo.tools.misc import file_path


@tagged("post_install", "-at_install")
class TestConfirmedOrder(TransactionCase):
    """SALEEXTRA-004: a confirmed order keeps the extra product and the multiplier agreed."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids |= cls.env.ref("uom.group_uom")
        cls.partner = cls.env["res.partner"].create({"name": "Customer"})
        cls.uom_dozen = cls.env.ref("uom.product_uom_dozen")
        cls.extra = cls._product("Extra", list_price=5.0)
        cls.new_extra = cls._product("New Extra", list_price=8.0)
        cls.main = cls._product(
            "Main",
            list_price=100.0,
            invoice_policy="delivery",
            uom_ids=[(6, 0, cls.uom_dozen.ids)],
            extra_product_id=cls.extra.id,
            extra_percent=10.0,
            extra_qty=2.0,
        )
        cls.plain = cls._product("Plain", list_price=30.0)

    @classmethod
    def _product(cls, name, **values):
        return cls.env["product.product"].create({"name": name, "type": "service", **values})

    def _order(self, *products, qty=10, confirm=True):
        with Form(self.env["sale.order"]) as so_form:
            so_form.partner_id = self.partner
            for product in products or [self.main]:
                with so_form.order_line.new() as so_line:
                    so_line.product_id = product
                    so_line.product_uom_qty = qty
        order = so_form.record
        if confirm:
            order.action_confirm()
        return order

    def _line(self, order, product):
        return order.order_line.filtered(lambda li: li.product_id == product)

    def _edit(self, order, product, **values):
        index = order.order_line.ids.index(self._line(order, product).id)
        with Form(order) as so_form, so_form.order_line.edit(index) as so_line:
            for name, value in values.items():
                setattr(so_line, name, value)

    def test_extra_product_removed_from_product(self):
        order = self._order()
        extra_line = self._line(order, self.extra)
        self.main.write({"extra_product_id": False, "extra_qty": 5.0, "extra_percent": 50.0})
        self._edit(order, self.main, product_uom_qty=12)
        self.assertEqual(len(order.order_line), 2)
        self.assertEqual(extra_line.product_uom_qty, 24)
        self.assertAlmostEqual(extra_line.price_unit, 10.0)

    def test_extra_product_replaced_on_product(self):
        order = self._order()
        extra_line = self._line(order, self.extra)
        self.main.write({"extra_product_id": self.new_extra.id, "extra_qty": 5.0})
        self._edit(order, self.main, product_uom_qty=12)
        self.assertFalse(self._line(order, self.new_extra))
        self.assertEqual(extra_line.product_uom_qty, 24)

        # outside the form as well
        self._line(order, self.main).product_uom_qty = 3
        order.order_line.check_extra_product()
        self.assertFalse(self._line(order, self.new_extra))
        self.assertEqual(extra_line.product_uom_qty, 6)

    def test_new_line_uses_current_settings(self):
        order = self._order()
        old_lines = order.order_line
        self.main.write({"extra_product_id": self.new_extra.id, "extra_qty": 5.0})
        with Form(order) as so_form, so_form.order_line.new() as so_line:
            so_line.product_id = self.main
            so_line.product_uom_qty = 1
        self.assertEqual(old_lines.mapped("product_uom_qty"), [10, 20])
        new_extra_line = self._line(order, self.new_extra)
        self.assertEqual(len(new_extra_line), 1)
        self.assertEqual(new_extra_line.product_uom_qty, 5)
        self.assertEqual(new_extra_line.state, "sale")

    def test_line_confirmed_without_extra_stays_without(self):
        order = self._order(self.main, self.plain)
        self.plain.extra_product_id = self.new_extra
        self._edit(order, self.plain, product_uom_qty=4)
        self.assertFalse(self._line(order, self.new_extra))

    def test_main_product_changed_sets_quantity_to_zero(self):
        order = self._order()
        old_extra_line = self._line(order, self.extra)
        other = self._product("Other", list_price=50.0, extra_product_id=self.new_extra.id, extra_qty=3.0)
        self._edit(order, self.main, product_id=other)
        self.assertEqual(old_extra_line.product_uom_qty, 0)
        self.assertFalse(old_extra_line.extra_main_line_id)
        self.assertEqual(self._line(order, self.new_extra).product_uom_qty, 30)

        # the old extra line no longer follows the main line
        self._line(order, other).qty_delivered = 4
        self.assertEqual(old_extra_line.qty_delivered, 0)
        self.assertEqual(old_extra_line.qty_to_invoice, 0)
        self.assertEqual(self._line(order, self.new_extra).qty_delivered, 12)

    def test_main_product_changed_to_product_without_extra(self):
        order = self._order()
        extra_line = self._line(order, self.extra)
        self._edit(order, self.main, product_id=self.plain)
        self.assertEqual(len(order.order_line), 2)
        self.assertEqual(extra_line.product_uom_qty, 0)
        self._line(order, self.plain).qty_delivered = 4
        self.assertEqual(extra_line.qty_delivered, 0)
        self.assertEqual(extra_line.qty_to_invoice, 0)

    def test_main_product_changed_same_extra_takes_new_multiplier(self):
        order = self._order()
        other = self._product("Other", list_price=50.0, extra_product_id=self.extra.id, extra_qty=3.0)
        self._edit(order, self.main, product_id=other)
        extra_line = self._line(order, self.extra)
        self.assertEqual(len(extra_line), 1)
        self.assertEqual(extra_line.product_uom_qty, 30)

    def test_partial_delivery_and_invoice_keep_multiplier(self):
        order = self._order()
        self.main.write({"extra_product_id": False, "extra_qty": 5.0})
        extra_line = self._line(order, self.extra)
        self._line(order, self.main).qty_delivered = 4
        self.assertEqual(extra_line.qty_delivered, 8)
        invoice = order._create_invoices()
        invoice_line = invoice.invoice_line_ids.filtered(lambda li: li.product_id == self.extra)
        self.assertEqual(invoice_line.quantity, 8)

    def test_quotation_uses_current_settings(self):
        order = self._order(confirm=False)
        self.main.write({"extra_product_id": self.new_extra.id, "extra_qty": 5.0})
        self._edit(order, self.main, product_uom_qty=12)
        self.assertFalse(self._line(order, self.extra))
        self.assertEqual(self._line(order, self.new_extra).product_uom_qty, 60)

        # same extra product, other multiplier: the one confirmed is the last one computed
        self.main.extra_qty = 3.0
        self._edit(order, self.main, product_uom_qty=10)
        self.main.extra_qty = 9.0
        order.action_confirm()
        self._edit(order, self.main, product_uom_qty=11)
        self.assertEqual(self._line(order, self.new_extra).product_uom_qty, 33)

    def _forget_and_migrate(self, order):
        """Bring the lines back to the state before 19.0.1.8.0, then run its migration."""
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE sale_order_line SET extra_qty_multiplier = NULL, extra_source_product_id = NULL "
            "WHERE order_id = %s",
            [order.id],
        )
        path = file_path("deltatech_sale_add_extra_line/migrations/19.0.1.8.0/post-migration.py")
        spec = importlib.util.spec_from_file_location("post_migration", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.migrate(self.env.cr, "19.0.1.7.0")
        self.env.invalidate_all()

    def test_migration_keeps_quantities(self):
        order = self._order(qty=1)
        main_line = self._line(order, self.main)
        extra_line = self._line(order, self.extra)
        main_line.product_uom_id = self.uom_dozen
        main_line.product_uom_qty = 5
        order.order_line.check_extra_product()
        self.assertEqual(extra_line.product_uom_qty, 120)

        self._forget_and_migrate(order)
        self.assertEqual(extra_line.extra_source_product_id, self.main)
        self.assertEqual(extra_line.extra_qty_multiplier, 2.0)

        # the setting changed after the order: the ratio on the order is the one agreed
        self.main.extra_qty = 7.0
        self._forget_and_migrate(order)
        self.assertEqual(extra_line.extra_qty_multiplier, 2.0)
        order.order_line.check_extra_product()
        self.assertEqual(extra_line.product_uom_qty, 120)

        # unknown multiplier: the quantity is left as it is
        extra_line.product_uom_qty = 0
        self._forget_and_migrate(order)
        self.assertEqual(extra_line.extra_qty_multiplier, 0.0)
        order.order_line.check_extra_product()
        self.assertEqual(extra_line.product_uom_qty, 0)

    def test_migration_converts_unit_of_measure(self):
        """The main line in boxes of 12, its product in units, as `uom.uom._compute_quantity` does."""
        unit = self.main.uom_id
        box = self.env["uom.uom"].create({"name": "Box 12", "relative_factor": 12.0, "relative_uom_id": unit.id})
        self.assertEqual(box._compute_quantity(20, unit), 240)
        # current multiplier, quantity of the main line in boxes, extra quantity -> multiplier recorded
        cases = [
            (1.0, 20, 240, 1.0),
            # the setting changed after the order: ratio of the quantities, in units
            (3.0, 20, 240, 1.0),
            (3.0, 20, 480, 2.0),
            # 12 x 0.333 = 3.996, rounded to 4 on the order: still the multiplier of the product
            (0.333, 1, 4, 0.333),
            # quantities 0: nothing to explain, or unknown
            (3.0, 0, 0, 3.0),
            (3.0, 0, 5, 0.0),
            (3.0, 20, 0, 0.0),
        ]
        for current, main_qty, extra_qty, expected in cases:
            with self.subTest(current=current, main_qty=main_qty, extra_qty=extra_qty):
                order = self._order(confirm=False)
                main_line = self._line(order, self.main)
                extra_line = self._line(order, self.extra)
                main_line.write({"product_uom_id": box.id, "product_uom_qty": main_qty})
                extra_line.product_uom_qty = extra_qty
                self.main.extra_qty = current
                order.action_confirm()
                self._forget_and_migrate(order)
                self.assertAlmostEqual(extra_line.extra_qty_multiplier, expected)
                # the next change of the order does not change the extra quantity
                order.order_line.check_extra_product()
                self.assertEqual(extra_line.product_uom_qty, extra_qty)
