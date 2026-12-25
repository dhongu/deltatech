# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestCurrentCost(TransactionCase):
    """The cost of today on the undelivered lines. The sales are made by a seller outside the
    bypass groups."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({"sale_margin_check_mode": "block", "sale_margin_current_cost": True})
        params = cls.env["ir.config_parameter"].sudo()
        params.set_str("sale.margin_limit", "0")
        params.set_str("sale.margin_limit_check_validate", "0")
        groups = cls.env.ref("base.group_user") | cls.env.ref("sales_team.group_sale_salesman_all_leads")
        cls.seller = cls.env["res.users"].create(
            {"name": "Current cost seller", "login": "current_cost_seller", "group_ids": [(6, 0, groups.ids)]}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Current cost customer"})
        cls.categories = {
            method: cls.env["product.category"].create({"name": method, "property_cost_method": method})
            for method in ("standard", "average", "fifo")
        }
        cls.product = cls._create_product("average")

    @classmethod
    def _create_product(cls, method, **values):
        product = cls.env["product.product"].create(
            {
                "name": f"Current cost {method}",
                "type": "consu",
                "is_storable": True,
                "list_price": 100.0,
                "taxes_id": False,
                "categ_id": cls.categories[method].id,
                **values,
            }
        )
        product.standard_price = 60.0
        warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.env["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, 100)
        return product

    def _line(self, product=None, quantity=4, order_values=None, **values):
        product = product or self.product
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (0, 0, {"product_id": product.id, "product_uom_qty": quantity, "price_unit": 100.0, **values})
                ],
                **(order_values or {}),
            }
        )
        self.env.flush_all()
        return order.order_line

    def _confirm(self, line):
        line.order_id.with_user(self.seller).action_confirm()
        self.env.flush_all()

    def _deliver(self, line, quantity):
        picking = line.order_id.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))
        picking.move_ids.quantity = quantity
        picking.move_ids.picked = True
        picking._action_done()
        self.env.flush_all()
        self.env.invalidate_all()

    def _run_cron(self):
        with patch.object(self.env.registry["ir.cron"], "_commit_progress", lambda *args, **kwargs: float("inf")):
            self.env["sale.order.line"]._cron_refresh_current_cost()
        self.env.flush_all()
        self.env.invalidate_all()

    def test_off_nothing_changes(self):
        self.company.sale_margin_current_cost = False
        line = self._line(self._create_product("standard"))
        line.product_id.standard_price = 80.0
        self._run_cron()
        self.assertEqual(line.purchase_price, 60.0)
        line.order_id.action_refresh_current_cost()
        self.assertEqual(line.purchase_price, 60.0)
        line.product_id.standard_price = 120.0
        self._confirm(line)
        self.assertEqual(line.purchase_price, 60.0)
        line.purchase_price = 55.0
        self.assertFalse(line.purchase_price_manual)

    def test_cron_updates_cost_and_margin(self):
        for method in ("standard", "average", "fifo"):
            with self.subTest(method=method):
                line = self._line(self._create_product(method))
                line.product_id.standard_price = 80.0
                self._run_cron()
                self.assertEqual(line.purchase_price, 80.0)
                self.assertEqual(line.margin, 80.0)
                self.assertEqual(line.order_id.margin, 80.0)

    def test_confirmed_undelivered(self):
        for method in ("standard", "average"):
            with self.subTest(method=method):
                line = self._line(self._create_product(method))
                self._confirm(line)
                line.product_id.standard_price = 90.0
                self._run_cron()
                self.assertEqual(line.purchase_price, 90.0)

    def test_partially_and_entirely_delivered(self):
        for method in ("standard", "average"):
            with self.subTest(method=method):
                line = self._line(self._create_product(method))
                self._confirm(line)
                self._deliver(line, 1)
                self.assertEqual(line.qty_delivered, 1)
                line.product_id.standard_price = 80.0
                self._run_cron()
                # 1 delivered at 60, 3 to deliver at 80; the second run must not drift
                self.assertAlmostEqual(line.purchase_price, 75.0)
                self._run_cron()
                self.assertAlmostEqual(line.purchase_price, 75.0)
                # the refresh is not a cost typed by hand: the line keeps following the product
                self.assertFalse(line.purchase_price_manual)
                line.product_id.standard_price = 100.0
                self._run_cron()
                self.assertAlmostEqual(line.purchase_price, 90.0)
                self.assertFalse(line.purchase_price_manual)

                self._deliver(line, 3)
                self.assertEqual(line.qty_delivered, 4)
                line.product_id.standard_price = 500.0
                self._run_cron()
                self.assertAlmostEqual(line.purchase_price, 90.0)

    def test_invoiced_line_is_kept(self):
        product = self._create_product("standard", invoice_policy="order")
        line = self._line(product)
        self._confirm(line)
        line.order_id._create_invoices()
        self.env.flush_all()
        self.assertEqual(line.qty_invoiced, 4)
        product.standard_price = 80.0
        self._run_cron()
        self.assertEqual(line.purchase_price, 60.0)

    def test_confirmation_checks_the_cost_of_today(self):
        line = self._line(price_unit=70.0)
        self.product.standard_price = 90.0
        with self.assertRaises(UserError):
            line.order_id.with_user(self.seller).action_confirm()

    def test_confirmation_above_cost(self):
        line = self._line(self._create_product("standard"))
        line.product_id.standard_price = 90.0
        self._confirm(line)
        self.assertEqual(line.order_id.state, "sale")
        self.assertEqual(line.purchase_price, 90.0)

    def test_manual_cost_is_kept_until_the_delivery(self):
        line = self._line()
        line.purchase_price = 50.0
        self.assertTrue(line.purchase_price_manual)
        self.product.standard_price = 80.0
        self._run_cron()
        self.assertEqual(line.purchase_price, 50.0)
        self._confirm(line)
        self.assertEqual(line.purchase_price, 50.0)
        self._deliver(line, 4)
        self.assertEqual(line.purchase_price, 80.0)

    def test_manual_cost_reset(self):
        line = self._line(purchase_price=50.0)
        self.assertTrue(line.purchase_price_manual)
        self.assertEqual(line.purchase_price, 50.0)
        self.assertFalse(line.copy({"order_id": line.order_id.id}).purchase_price_manual)

        line.order_id.action_refresh_current_cost()
        self.assertFalse(line.purchase_price_manual)
        self.assertEqual(line.purchase_price, 60.0)

        line.purchase_price = 50.0
        line.product_id = self._create_product("standard")
        self.assertFalse(line.purchase_price_manual)
        self.assertEqual(line.purchase_price, 60.0)

    def test_button_keeps_the_mark_of_the_lines_not_updated(self):
        line = self._line()
        line.purchase_price = 50.0
        model = self.env.registry["sale.order.line"]
        with patch.object(model, "_cost_refresh_allowed", lambda line: False):
            line.order_id.action_refresh_current_cost()
        self.assertTrue(line.purchase_price_manual)
        self.assertEqual(line.purchase_price, 50.0)

    def test_line_without_system_cost_is_not_marked(self):
        """The system gives no cost to a delivery line, whatever the cost of its product."""
        order = self._line().order_id
        delivery = self.env["sale.order.line"].create(
            {"order_id": order.id, "product_id": self.product.id, "is_delivery": True, "purchase_price": 0.0}
        )
        self.assertFalse(delivery.purchase_price_manual)
        delivery.purchase_price = 15.0
        self.assertTrue(delivery.purchase_price_manual)

    def test_form_does_not_mark_the_computed_cost(self):
        self.env.user.group_ids += self.env.ref("deltatech_sale_margin.group_sale_margin")
        with Form(self.env["sale.order"]) as form:
            form.partner_id = self.partner
            with form.order_line.new() as line_form:
                line_form.product_id = self.product
            with form.order_line.new() as line_form:
                line_form.product_id = self.product
                line_form.purchase_price = 45.0
        self.assertEqual(form.record.order_line.mapped("purchase_price_manual"), [False, True])

    def test_currency_and_unit(self):
        currency = self.env["res.currency"].create(
            {
                "name": "TCC",
                "symbol": "T",
                "rate_ids": [(0, 0, {"name": "2020-01-01", "rate": 0.5, "company_id": self.company.id})],
            }
        )
        pricelist = self.env["product.pricelist"].create({"name": "TCC", "currency_id": currency.id})
        dozen = self.env.ref("uom.product_uom_dozen")
        line = self._line(
            self._create_product("standard"),
            quantity=1,
            order_values={"pricelist_id": pricelist.id},
            product_uom_id=dozen.id,
            price_unit=1000.0,
        )
        line.product_id.standard_price = 80.0
        self._run_cron()
        self.assertAlmostEqual(line.purchase_price, 480.0)
        self._confirm(line)
        line.product_id.standard_price = 100.0
        self._run_cron()
        self.assertAlmostEqual(line.purchase_price, 600.0)

    def test_two_companies(self):
        other = self.env["res.company"].create({"name": "Current cost company"})
        self.assertFalse(other.sale_margin_current_cost)
        self.env.user.company_ids += other
        product = self._create_product("standard")
        product.with_company(other).standard_price = 10.0
        order = (
            self.env["sale.order"]
            .with_company(other)
            .create(
                {
                    "partner_id": self.partner.id,
                    "company_id": other.id,
                    "order_line": [(0, 0, {"product_id": product.id, "price_unit": 100.0})],
                }
            )
        )
        line = self._line(product)
        product.standard_price = 80.0
        product.with_company(other).standard_price = 20.0
        self._run_cron()
        self.assertEqual(line.purchase_price, 80.0)
        self.assertEqual(order.order_line.purchase_price, 10.0)
        other.sale_margin_current_cost = True
        self._run_cron()
        self.assertEqual(order.order_line.purchase_price, 20.0)

    def test_cron_age_limits(self):
        old = fields.Datetime.now() - timedelta(days=100)
        quotation = self._line(order_values={"date_order": old})
        sale = self._line()
        self._confirm(sale)
        sale.order_id.date_order = old
        self.product.standard_price = 80.0
        self._run_cron()
        self.assertEqual(quotation.purchase_price, 60.0)
        self.assertEqual(sale.purchase_price, 80.0)
        self.company.sale_margin_quotation_days = 120
        self._run_cron()
        self.assertEqual(quotation.purchase_price, 80.0)

    def test_cron_skips_a_failing_line(self):
        lines = [self._line(), self._line(), self._line()]
        self.product.standard_price = 80.0
        model = self.env.registry["sale.order.line"]
        original = model._refresh_standard_cost

        def refresh(line):
            if line == lines[1]:
                raise ValueError("broken line")
            return original(line)

        with (
            patch.object(model, "_refresh_standard_cost", refresh),
            mute_logger("odoo.addons.deltatech_sale_margin.models.sale"),
        ):
            self._run_cron()
        self.assertEqual([line.purchase_price for line in lines], [80.0, 60.0, 80.0])

    def test_button_needs_the_cost_group(self):
        line = self._line()
        with self.assertRaises(AccessError):
            line.order_id.with_user(self.seller).action_refresh_current_cost()

    def test_line_under_cost_can_be_described(self):
        """A line whose cost went over the price: the description can change, the price cannot."""
        # a price typed by hand (other than the technical one) stays when the quantity changes
        line = self._line(price_unit=70.0, technical_price_unit=100.0)
        self._confirm(line)
        self.product.standard_price = 90.0
        self._run_cron()
        self.assertEqual(line.purchase_price, 90.0)
        line = line.with_user(self.seller)
        line.name = "Another description"
        line.product_uom_qty = 5
        self.assertEqual(line.price_unit, 70.0)
        for vals in ({"price_unit": 65.0}, {"discount": 5.0}):
            with self.subTest(vals=vals), self.assertRaises(UserError):
                line.write(vals)
