# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPalletIssues(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Pallet"})
        cls.pallet = cls.env["product.product"].create({"name": "Pallet", "type": "consu", "list_price": 20})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Bricks",
                "type": "consu",
                "list_price": 5,
                "pallet_product_id": cls.pallet.id,
                "pallet_qty_min": 10,
            }
        )

    def test_onchange_registered_under_own_name(self):
        # PALLET-002 (#3463): a generic `onchange_order_line` is overridden without
        # super() by other addons (deltatech_sale_add_extra_line), so only one runs.
        names = [
            getattr(method, "__name__", "") for method in self.env["sale.order"]._onchange_methods.get("order_line", [])
        ]
        self.assertIn("_onchange_order_line_pallet", names)

    def test_pallet_line_removed_with_last_main_product(self):
        # PALLET-003 (#3464)
        order_form = Form(self.env["sale.order"])
        order_form.partner_id = self.partner
        with order_form.order_line.new() as line:
            line.product_id = self.product
            line.product_uom_qty = 20
        pallet_lines = [
            i for i in range(len(order_form.order_line)) if order_form.order_line.edit(i).product_id == self.pallet
        ]
        self.assertEqual(len(pallet_lines), 1)
        self.assertEqual(order_form.order_line.edit(pallet_lines[0]).product_uom_qty, 2)

        main_index = next(
            i for i in range(len(order_form.order_line)) if order_form.order_line.edit(i).product_id == self.product
        )
        order_form.order_line.remove(main_index)
        order = order_form.save()
        self.assertFalse(order.order_line.filtered(lambda sol: sol.product_id == self.pallet))

    def test_manual_pallet_line_kept(self):
        order_form = Form(self.env["sale.order"])
        order_form.partner_id = self.partner
        with order_form.order_line.new() as line:
            line.product_id = self.pallet
            line.product_uom_qty = 3
        order = order_form.save()
        self.assertEqual(order.order_line.product_id, self.pallet)
        self.assertEqual(order.order_line.product_uom_qty, 3)

    def test_pallet_price_dependencies(self):
        # PALLET-004 (#3465)
        template = self.product.product_tmpl_id
        self.assertEqual(template.pallet_price, 20 + 10 * 5)
        self.pallet.list_price = 30
        self.assertEqual(template.pallet_price, 30 + 10 * 5)
        template.list_price = 6
        self.assertEqual(template.pallet_price, 30 + 10 * 6)
        template.pallet_qty_min = 5
        self.assertEqual(template.pallet_price, 30 + 5 * 6)

    def test_pallet_status_uses_commercial_partner(self):
        # #4544: invoice issued to a child invoice address must still show the customer's pallets
        self.pallet.categ_id = self.env["product.category"].create({"name": "Pallets", "pallet": True})
        invoice_address = self.env["res.partner"].create(
            {"name": "Test Pallet Invoice", "type": "invoice", "parent_id": self.partner.id}
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "partner_invoice_id": invoice_address.id,
                "order_line": [(0, 0, {"product_id": self.pallet.id, "product_uom_qty": 2})],
            }
        )
        order.action_confirm()
        self.env.flush_all()  # sale.report is a SQL view
        invoice = self.env["account.move"].create({"move_type": "out_invoice", "partner_id": invoice_address.id})

        action = invoice.show_pallets_status()
        lines = self.env["sale.report"].search(action["domain"])
        self.assertTrue(lines)
        self.assertEqual(lines.order_reference, order)

    def _pallet_qty(self, order_form):
        return sum(
            order_form.order_line.edit(i).product_uom_qty
            for i in range(len(order_form.order_line))
            if order_form.order_line.edit(i).product_id == self.pallet
        )

    def test_pallets_on_summed_quantity_of_lines(self):
        # #4523: two products sharing a pallet, 6 + 6 units at 10 per pallet -> 1 pallet
        other = self.env["product.product"].create(
            {
                "name": "Bricks B",
                "type": "consu",
                "list_price": 5,
                "pallet_product_id": self.pallet.id,
                "pallet_qty_min": 10,
            }
        )
        order_form = Form(self.env["sale.order"])
        order_form.partner_id = self.partner
        with order_form.order_line.new() as line:
            line.product_id = self.product
            line.product_uom_qty = 6
        self.assertEqual(self._pallet_qty(order_form), 0)
        with order_form.order_line.new() as line:
            line.product_id = other
            line.product_uom_qty = 6
        self.assertEqual(self._pallet_qty(order_form), 1)

        order = order_form.save()
        pallet_line = order.order_line.filtered(lambda sol: sol.product_id == self.pallet)
        self.assertEqual(pallet_line.product_uom_qty, 1)
        self.assertTrue(pallet_line.is_pallet_line)

    def test_pallets_summed_with_different_minimum_quantities(self):
        # #4523: 5 units at 10 per pallet + 10 units at 20 per pallet = 1 full pallet
        other = self.env["product.product"].create(
            {
                "name": "Blocks",
                "type": "consu",
                "list_price": 5,
                "pallet_product_id": self.pallet.id,
                "pallet_qty_min": 20,
            }
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (0, 0, {"product_id": self.product.id, "product_uom_qty": 5}),
                    (0, 0, {"product_id": other.id, "product_uom_qty": 10}),
                ],
            }
        )
        pallets = order.recompute_pallet_lines(delete_if_under=True)
        self.assertEqual(pallets[self.pallet.id]["product_uom_qty"], 1)
        pallets = order.recompute_pallet_lines(delete_if_under=False)
        self.assertEqual(pallets[self.pallet.id]["product_uom_qty"], 1)
        order.order_line.filtered(lambda sol: sol.product_id == other).product_uom_qty = 11
        self.assertEqual(order.recompute_pallet_lines(delete_if_under=True)[self.pallet.id]["product_uom_qty"], 1)
        self.assertEqual(order.recompute_pallet_lines(delete_if_under=False)[self.pallet.id]["product_uom_qty"], 2)
