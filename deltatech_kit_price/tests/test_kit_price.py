# © 2026 Deltatech
# See README.rst file on the addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestKitPrice(TransactionCase):
    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Test Partner"})

        self.component_a = self.env["product.product"].create(
            {"name": "Component A", "type": "consu", "standard_price": 10.0}
        )
        self.component_b = self.env["product.product"].create(
            {"name": "Component B", "type": "consu", "standard_price": 20.0}
        )
        self.kit_product = self.env["product.product"].create({"name": "Kit Product", "type": "consu"})

        self._delete_orderpoints(self.component_a | self.component_b | self.kit_product)

        self.bom = self.env["mrp.bom"].create(
            {
                "product_tmpl_id": self.kit_product.product_tmpl_id.id,
                "product_id": self.kit_product.id,
                "type": "phantom",
                "bom_line_ids": [
                    (0, 0, {"product_id": self.component_a.id, "product_qty": 1}),
                    (0, 0, {"product_id": self.component_b.id, "product_qty": 2}),
                ],
            }
        )

    def _delete_orderpoints(self, products):
        """Delete the reordering rules created automatically (deltatech_auto_reorder_rule).

        Odoo refuses a kit bill of materials on a product that has a reordering rule.
        """
        self.env["stock.warehouse.orderpoint"].search([("product_id", "in", products.ids)]).unlink()

    def test_kit_purchase_price(self):
        sale_order = self.env["sale.order"].create({"partner_id": self.partner.id})
        sale_order_line = self.env["sale.order.line"].create(
            {"order_id": sale_order.id, "product_id": self.kit_product.id, "product_uom_qty": 1}
        )

        # purchase_price is computed by sale_margin
        # deltatech_kit_price overrides _compute_purchase_price to use BoM price for kits
        # BoM price = 1 * 10.0 + 2 * 20.0 = 50.0

        sale_order_line._compute_purchase_price()
        self.assertEqual(sale_order_line.purchase_price, 50.0)

    def test_kit_purchase_price_multi_currency(self):
        # Setup currency EUR
        currency_eur = self.env.ref("base.EUR")
        currency_eur.active = True

        # Set exchange rate: 1 Company Currency = 0.5 EUR
        self.env["res.currency.rate"].create(
            {"currency_id": currency_eur.id, "rate": 0.5, "name": "2026-01-01", "company_id": self.env.company.id}
        )

        # Create a pricelist in EUR to force the SO currency
        pricelist_eur = self.env["product.pricelist"].create(
            {
                "name": "EUR Pricelist",
                "currency_id": currency_eur.id,
            }
        )

        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "pricelist_id": pricelist_eur.id,
            }
        )
        # Verify SO currency
        self.assertEqual(sale_order.currency_id, currency_eur)

        sale_order_line = self.env["sale.order.line"].create(
            {"order_id": sale_order.id, "product_id": self.kit_product.id, "product_uom_qty": 1}
        )

        # purchase_price should be computed during creation, but let's call it explicitly to be sure
        sale_order_line._compute_purchase_price()

        # BoM price in company currency = 50.0
        # Expected price in EUR = 50.0 * 0.5 = 25.0

        self.assertAlmostEqual(sale_order_line.purchase_price, 25.0)

    def test_non_kit_keeps_standard_price(self):
        sale_order = self.env["sale.order"].create({"partner_id": self.partner.id})
        line = self.env["sale.order.line"].create(
            {"order_id": sale_order.id, "product_id": self.component_b.id, "product_uom_qty": 1}
        )
        self.assertEqual(line.purchase_price, 20.0)

    def test_kit_template_bom_and_line_uom(self):
        # BoM defined on the template only (no variant) must be found as fallback
        kit_tmpl = self.env["product.product"].create({"name": "Kit Template", "type": "consu"})
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": kit_tmpl.product_tmpl_id.id,
                "type": "phantom",
                "bom_line_ids": [(0, 0, {"product_id": self.component_a.id, "product_qty": 3})],
            }
        )
        sale_order = self.env["sale.order"].create({"partner_id": self.partner.id})
        line = self.env["sale.order.line"].create(
            {"order_id": sale_order.id, "product_id": kit_tmpl.id, "product_uom_qty": 1}
        )
        self.assertEqual(line.get_available_phantom_bom_id().product_tmpl_id, kit_tmpl.product_tmpl_id)
        self.assertEqual(line.purchase_price, 30.0)

        # cost is converted to the sale line UoM (Dozens)
        line.product_uom_id = self.env.ref("uom.product_uom_dozen")
        self.assertAlmostEqual(line.purchase_price, 360.0)

    def test_kit_fallback_ignores_other_variant_bom(self):
        """KITPRICE-001: fallback-ul pe template nu alege BoM-ul altei variante."""
        color = self.env["product.attribute"].create(
            {
                "name": "Size",
                "value_ids": [(0, 0, {"name": "S"}), (0, 0, {"name": "L"})],
            }
        )
        tmpl = self.env["product.template"].create(
            {
                "name": "Variant Kit",
                "type": "consu",
                "attribute_line_ids": [(0, 0, {"attribute_id": color.id, "value_ids": [(6, 0, color.value_ids.ids)]})],
            }
        )
        self._delete_orderpoints(tmpl.product_variant_ids)
        var_s, var_l = tmpl.product_variant_ids
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": tmpl.id,
                "product_id": var_l.id,
                "type": "phantom",
                "bom_line_ids": [(0, 0, {"product_id": self.component_a.id, "product_qty": 1})],
            }
        )
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        line = self.env["sale.order.line"].create({"order_id": order.id, "product_id": var_s.id, "product_uom_qty": 1})
        self.assertFalse(line.get_available_phantom_bom_id())
        generic = self.env["mrp.bom"].create(
            {
                "product_tmpl_id": tmpl.id,
                "type": "phantom",
                "bom_line_ids": [(0, 0, {"product_id": self.component_b.id, "product_qty": 1})],
            }
        )
        self.assertEqual(line.get_available_phantom_bom_id(), generic)

    def _nested_kit(self):
        """Kit = 1 x A (10) + 2 x B (20) + 1 sub-kit of 2 x C (5) = 60; the cost on the cards of
        the kit and of the sub-kit is wrong on purpose."""
        category = self.env["product.category"].create({"name": "Kit AVCO", "property_cost_method": "average"})
        component_c = self.env["product.product"].create(
            {"name": "Component C", "type": "consu", "standard_price": 5.0}
        )
        sub_kit = self.env["product.product"].create({"name": "Sub Kit", "type": "consu", "standard_price": 1.0})
        products = self.component_a | self.component_b | component_c
        self._delete_orderpoints(component_c | sub_kit)
        (products | self.kit_product | sub_kit).categ_id = category
        products.is_storable = True
        for product, cost in ((self.component_a, 10.0), (self.component_b, 20.0), (component_c, 5.0)):
            product.standard_price = cost
        self.kit_product.standard_price = 7.0
        sub_kit.standard_price = 1.0
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": sub_kit.product_tmpl_id.id,
                "type": "phantom",
                "bom_line_ids": [(0, 0, {"product_id": component_c.id, "product_qty": 2})],
            }
        )
        self.bom.bom_line_ids = [(0, 0, {"product_id": sub_kit.id, "product_qty": 1})]
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        for product in products:
            self.env["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, 100)
        return products

    def _confirmed_kit_line(self, quantity):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [(0, 0, {"product_id": self.kit_product.id, "product_uom_qty": quantity})],
            }
        )
        self.env.flush_all()
        self.assertAlmostEqual(order.order_line.purchase_price, 60.0, msg="quotation, with the sub-kit exploded")
        order.action_confirm()
        self.env.flush_all()
        return order.order_line

    def _deliver(self, picking, ratio=1.0):
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty * ratio
            move.picked = True
        picking._action_done()
        self.env.flush_all()
        self.env.invalidate_all()

    def test_nested_kit_until_and_after_delivery(self):
        components = self._nested_kit()
        line = self._confirmed_kit_line(1)
        self.assertAlmostEqual(line.purchase_price, 60.0, msg="confirmed, not delivered")

        self._deliver(line.order_id.picking_ids)
        self.assertAlmostEqual(line.purchase_price, 60.0, msg="delivered")

        # the components get more expensive: a delivered line keeps the cost of the delivery
        for component in components:
            component.standard_price *= 3
        line._compute_purchase_price()
        self.assertAlmostEqual(line.purchase_price, 60.0, msg="delivered, recomputed later")

    def test_kit_partially_delivered(self):
        components = self._nested_kit()
        line = self._confirmed_kit_line(4)
        self._deliver(line.order_id.picking_ids, ratio=0.25)
        self.assertEqual(line.qty_delivered, 1)
        self.assertAlmostEqual(line.purchase_price, 60.0)

        for component in components:
            component.standard_price *= 3
        line._compute_purchase_price()
        # 1 kit at the delivered cost (60), 3 kits at the cost of today (180)
        self.assertAlmostEqual(line.purchase_price, 150.0)

        # the second kit leaves at the new cost, without a recomputation asked by hand
        backorder = line.order_id.picking_ids.filtered(lambda picking: picking.state != "done")
        self._deliver(backorder, ratio=1 / 3)
        self.assertEqual(line.qty_delivered, 2)
        # 1 kit delivered at 60, 1 delivered at 180, 2 at the cost of today (180)
        self.assertAlmostEqual(line.purchase_price, 150.0)

    def test_kit_at_standard_cost_keeps_the_cost_of_the_quotation(self):
        """At standard cost the confirmation does not touch the cost, not even one typed by hand."""
        self._nested_kit()
        self.kit_product.categ_id = self.env["product.category"].create(
            {"name": "Kit standard", "property_cost_method": "standard"}
        )
        self.kit_product.standard_price = 7.0
        line = self._confirmed_kit_line(1)
        self.assertAlmostEqual(line.purchase_price, 60.0)

        order = line.order_id.copy()
        order.order_line.purchase_price = 42.0
        self.env.flush_all()
        order.action_confirm()
        self.env.flush_all()
        self.assertAlmostEqual(order.order_line.purchase_price, 42.0)
