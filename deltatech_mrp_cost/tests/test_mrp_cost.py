# Part of Odoo. See LICENSE file for full copyright and licensing details.

from datetime import timedelta

from odoo import fields
from odoo.tests import Form, tagged

from odoo.addons.mrp.tests.common import TestMrpCommon


class TestMrpOrder(TestMrpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.ref("base.group_user").write({"implied_ids": [(4, cls.env.ref("stock.group_production_lot").id)]})
        unrestricted_group = cls.env.ref("deltatech_restricted_access", raise_if_not_found=False)
        if unrestricted_group:
            cls.env.ref("base.group_user").write({"implied_ids": [(4, unrestricted_group.id)]})

    def test_basic(self):
        """Checks a basic manufacturing order: no routing (thus no workorders), no lot and
        consume strictly what's needed."""

        self.bom_1.write(
            {
                "overhead_amount": 100.0,
                "duration": 2.0,
                "utility_consumption": 10.0,
                "net_salary_rate": 20.0,
                "salary_contributions": 5.0,
            }
        )
        self.assertEqual(self.bom_1.duration, 2.0)

        self.product_1.is_storable = True
        self.product_2.is_storable = True
        self.env["stock.quant"].create(
            {
                "location_id": self.stock_location.id,
                "product_id": self.product_1.id,
                "inventory_quantity": 500,
            }
        ).action_apply_inventory()
        self.env["stock.quant"].create(
            {
                "location_id": self.stock_location.id,
                "product_id": self.product_2.id,
                "inventory_quantity": 500,
            }
        ).action_apply_inventory()

        test_date_planned = fields.Datetime.now() - timedelta(days=1)
        test_quantity = 2.0  # bom_1 has product_qty = 4.0

        man_order = (
            self.env["mrp.production"]
            .with_user(self.user_mrp_user)
            .create(
                {
                    "product_id": self.product_4.id,
                    "bom_id": self.bom_1.id,
                    "product_uom_id": self.product_4.uom_id.id,
                    "product_qty": test_quantity,
                    "date_start": test_date_planned,
                    "location_src_id": self.stock_location.id,
                    "location_dest_id": self.output_location.id,
                }
            )
        )
        # self.env.cr.commit()
        # man_order.refresh()
        # print(f"DEBUG TEST: man_order={man_order.id}, duration={man_order.duration_cost}")

        # Check if values are copied from BoM and adjusted for quantity
        # duration = test_qty / bom_qty * bom_duration = 2.0 / 4.0 * 2.0 = 1.0
        self.assertEqual(man_order.overhead_amount, 100.0)
        self.assertEqual(man_order.duration_cost, 1.0)
        self.assertEqual(man_order.utility_consumption, 10.0)
        self.assertEqual(man_order.net_salary_rate, 20.0)
        self.assertEqual(man_order.salary_contributions, 5.0)

        man_order.action_confirm()

        # Check amount calculation before production
        # amount = materials + overhead + (utility + net_salary + contributions) * duration
        # materials = (product_1 price * 2) + (product_2 price * 1)  (since bom is for 4, and we make 2)
        # Note: TestMrpCommon setup product standard prices are usually 0 unless set.
        self.product_1.standard_price = 10.0
        self.product_2.standard_price = 20.0

        man_order._compute_amount()

        total_materials = 0.0
        for move in man_order.move_raw_ids:
            total_materials += move.product_id.standard_price * move.product_qty

        extra_costs = (
            man_order.overhead_amount
            + (man_order.utility_consumption + man_order.net_salary_rate + man_order.salary_contributions)
            * man_order.duration_cost
        )

        expected_amount = total_materials + extra_costs
        self.assertAlmostEqual(man_order.amount, expected_amount)
        self.assertAlmostEqual(man_order.calculate_price, expected_amount / 2.0)

    def test_report_with_move_values(self):
        """The production order report reads the Odoo 19 move values of a done order."""
        avco_category = self.env["product.category"].create(
            {"name": "AVCO", "property_cost_method": "average", "property_valuation": "real_time"}
        )
        (self.product_1 | self.product_2 | self.product_4).categ_id = avco_category
        self.product_1.write({"is_storable": True, "standard_price": 10.0})
        self.product_2.write({"is_storable": True, "standard_price": 20.0})
        for product in self.product_1 | self.product_2:
            self.env["stock.quant"].create(
                {"location_id": self.stock_location.id, "product_id": product.id, "inventory_quantity": 500}
            ).action_apply_inventory()
        self.product_4.is_storable = True

        man_order = self.env["mrp.production"].create(
            {
                "product_id": self.product_4.id,
                "bom_id": self.bom_1.id,
                "product_uom_id": self.product_4.uom_id.id,
                "product_qty": 2.0,
                "location_src_id": self.stock_location.id,
                "location_dest_id": self.output_location.id,
            }
        )
        man_order.action_confirm()
        man_order.qty_producing = 2.0
        man_order.move_raw_ids.picked = True
        man_order.button_mark_done()
        self.assertEqual(man_order.state, "done")

        raw_value = sum(man_order.move_raw_ids.mapped("value"))
        finished_value = sum(man_order.move_finished_ids.mapped("value"))
        self.assertGreater(raw_value, 0.0)
        self.assertGreater(finished_value, 0.0)

        html = self.env["ir.actions.report"]._render_qweb_html("mrp.report_mrporder", man_order.ids)[0].decode()
        self.assertIn("Finished Products", html)
        self.assertIn(f"{finished_value:.2f}", html)
        for move in man_order.move_raw_ids:
            self.assertIn(f"{move.value:.2f}", html)


@tagged("post_install", "-at_install")
class TestMrpCostForm(TestMrpCommon):
    def test_cost_tab_edits_duration_cost(self):
        """Issue #3400: the Costs tab must expose the duration used by the cost
        formulas (duration_cost, hours), not the native real duration."""
        self.bom_1.write({"duration": 2.0, "net_salary_rate": 20.0})
        mo_form = Form(self.env["mrp.production"])
        mo_form.product_id = self.product_4
        mo_form.bom_id = self.bom_1
        mo_form.product_qty = 4.0
        mo = mo_form.save()
        self.assertEqual(mo.duration_cost, 2.0)

        with Form(mo) as mo_form:
            mo_form.duration_cost = 3.0
        self.assertEqual(mo.duration_cost, 3.0)

        arch = self.env["mrp.production"].get_view(self.env.ref("mrp.mrp_production_form_view").id)["arch"]
        self.assertIn('name="duration_cost"', arch)

    def test_create_keeps_given_costs(self):
        """MRPCOST-003: the BoM only fills the costs not given at creation."""
        self.bom_1.write({"overhead_amount": 100.0, "duration": 2.0, "net_salary_rate": 20.0})
        production = self.env["mrp.production"].create(
            {
                "product_id": self.product_4.id,
                "bom_id": self.bom_1.id,
                "product_uom_id": self.product_4.uom_id.id,
                "product_qty": 2.0,
                "overhead_amount": 40.0,
                "duration_cost": 3.0,
            }
        )
        self.assertEqual(production.overhead_amount, 40.0)
        self.assertEqual(production.duration_cost, 3.0)
        self.assertEqual(production.net_salary_rate, 20.0, "Costs not given come from the BoM")

        amount = production.amount
        production.overhead_amount = 50.0
        self.assertAlmostEqual(production.amount, amount + 10.0, msg="The amount follows the costs")
