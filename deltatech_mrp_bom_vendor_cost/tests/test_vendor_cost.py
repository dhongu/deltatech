# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestVendorCost(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.currency = cls.company.currency_id
        cls.vendor = cls.env["res.partner"].create({"name": "Mill"})
        cls.vendor2 = cls.env["res.partner"].create({"name": "Second Mill"})
        cls.fabric = cls._product("Fabric", 12.0, [(1, 10.0), (100, 8.0)])
        cls.label = cls._product("Label", 0.5, [(1000, 0.1)])
        cls.thread = cls._product("Thread", 3.0)
        cls.shirt = cls._product("Shirt", 7.0)
        cls.bom = cls._bom(cls.shirt, [(cls.fabric, 2), (cls.label, 1), (cls.thread, 1)])
        cls.user = new_test_user(cls.env, login="vendor_cost_user", groups="mrp.group_mrp_user")
        cls.manager = new_test_user(
            cls.env, login="vendor_cost_manager", groups="mrp.group_mrp_manager,product.group_product_manager"
        )

    @classmethod
    def _product(cls, name, cost=0.0, prices=(), **vals):
        return cls.env["product.product"].create(
            {
                "name": name,
                "is_storable": True,
                "standard_price": cost,
                "seller_ids": [
                    Command.create({"partner_id": cls.vendor.id, "min_qty": qty, "price": price})
                    for qty, price in prices
                ],
                **vals,
            }
        )

    @classmethod
    def _bom(cls, product, components, **vals):
        return cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": product.product_tmpl_id.id,
                "product_qty": 1,
                "bom_line_ids": [
                    Command.create({"product_id": component.id, "product_qty": qty}) for component, qty in components
                ],
                **vals,
            }
        )

    def _cost(self, bom, quantity, product=None, **options):
        product = product or bom.product_tmpl_id.product_variant_id
        result = bom._get_vendor_cost(product, quantity, options)
        return result, {line["name"]: line for line in result["lines"]}

    def test_price_breaks(self):
        result, lines = self._cost(self.bom, 10)
        self.assertEqual(lines["Fabric"]["state"], "vendor")
        self.assertAlmostEqual(lines["Fabric"]["cost"], 200)
        # below the first price break: the first price, with a warning
        self.assertEqual(lines["Label"]["state"], "below_min")
        self.assertAlmostEqual(lines["Label"]["cost"], 1)
        self.assertEqual(lines["Thread"]["state"], "no_vendor")
        self.assertAlmostEqual(lines["Thread"]["cost"], 30)
        self.assertAlmostEqual(result["total"], 231)
        result, lines = self._cost(self.bom, 50)
        self.assertAlmostEqual(lines["Fabric"]["cost"], 800)

    def test_below_min_uses_first_break(self):
        self.label.seller_ids = [Command.create({"partner_id": self.vendor.id, "min_qty": 5000, "price": 0.05})]
        lines = self._cost(self.bom, 10)[1]
        self.assertAlmostEqual(lines["Label"]["unit_cost"], 0.1)

    def test_component_used_twice(self):
        """The price break is reached by the total quantity of the component"""
        collar = self._product("Collar")
        self._bom(collar, [(self.fabric, 1)])
        self.bom.bom_line_ids = [Command.create({"product_id": collar.id, "product_qty": 1})]
        lines = self._cost(self.bom, 40)[1]
        self.assertNotIn("Collar", lines)
        self.assertAlmostEqual(lines["Fabric"]["quantity"], 120)
        self.assertAlmostEqual(lines["Fabric"]["unit_cost"], 8)

    def test_uom_discount_currency_date(self):
        currency = self.env.ref("base.EUR")
        if currency == self.currency:
            currency = self.env.ref("base.USD")
        currency.active = True
        currency.rate_ids.unlink()
        self.env["res.currency.rate"].create(
            [
                {"currency_id": currency.id, "company_id": self.company.id, "name": "2026-01-01", "rate": 0.5},
                {"currency_id": currency.id, "company_id": self.company.id, "name": "2026-06-01", "rate": 0.25},
            ]
        )
        dozen = self.env.ref("uom.product_uom_dozen")
        button = self._product("Button", 1.0)
        button.seller_ids = [
            Command.create(
                {
                    "partner_id": self.vendor.id,
                    "min_qty": 2,
                    "uom_id": dozen.id,
                    "price": 12.0,
                    "discount": 10,
                    "currency_id": currency.id,
                }
            )
        ]
        bom = self._bom(self._product("Coat"), [(button, 6)])
        # 24 pieces = 2 dozens; 12 / 12 * 0.9 = 0.9 in the vendor currency
        lines = self._cost(bom, 4, date=fields.Date.to_date("2026-02-01"))[1]
        self.assertEqual(lines["Button"]["state"], "vendor")
        self.assertAlmostEqual(lines["Button"]["unit_cost"], 1.8)
        lines = self._cost(bom, 4, date=fields.Date.to_date("2026-07-01"))[1]
        self.assertAlmostEqual(lines["Button"]["unit_cost"], 3.6)

    def test_bom_unit(self):
        """The batch is in the unit of the bill of materials, the cost price in the unit of the product"""
        self.bom.write({"uom_id": self.env.ref("uom.product_uom_dozen").id})
        wizard = self.env["mrp.bom.vendor.cost"].create({"bom_id": self.bom.id, "quantity": 1})
        self.assertAlmostEqual(wizard.total_cost, 2 * 10 + 0.1 + 3)
        self.assertAlmostEqual(wizard.standard_price, 84)
        wizard.with_user(self.manager).action_set_standard_price()
        self.assertAlmostEqual(self.shirt.standard_price, 23.1 / 12)

    def test_subassembly_modes(self):
        sleeve = self._product("Sleeve", 9.0)
        self._bom(sleeve, [(self.thread, 2)])
        bom = self._bom(self._product("Jacket"), [(sleeve, 1)])
        self.assertAlmostEqual(self._cost(bom, 1, subassembly_mode="bom")[0]["total"], 6)
        # no vendor: the own bill of materials or, when always purchased, the current cost
        self.assertAlmostEqual(self._cost(bom, 1, subassembly_mode="vendor")[0]["total"], 6)
        result, lines = self._cost(bom, 1, subassembly_mode="purchase")
        self.assertAlmostEqual(result["total"], 9)
        self.assertEqual(lines["Sleeve"]["state"], "no_vendor")
        sleeve.seller_ids = [Command.create({"partner_id": self.vendor.id, "price": 5.0})]
        self.assertAlmostEqual(self._cost(bom, 1, subassembly_mode="bom")[0]["total"], 6)
        self.assertAlmostEqual(self._cost(bom, 1, subassembly_mode="vendor")[0]["total"], 5)
        self.assertAlmostEqual(self._cost(bom, 1, subassembly_mode="purchase")[0]["total"], 5)

    def test_kit_always_exploded(self):
        kit = self._product("Button Set", 50.0, [(1, 40.0)], is_storable=False, type="consu")
        self._bom(kit, [(self.thread, 1)], type="phantom")
        bom = self._bom(self._product("Dress"), [(kit, 1)])
        self.assertAlmostEqual(self._cost(bom, 1, subassembly_mode="purchase")[0]["total"], 3)

    def test_vendor_without_price(self):
        self.thread.seller_ids = [Command.create({"partner_id": self.vendor.id, "price": 0})]
        lines = self._cost(self.bom, 1)[1]
        self.assertEqual(lines["Thread"]["state"], "no_price")
        self.assertAlmostEqual(lines["Thread"]["cost"], 3)

    def test_last_purchase(self):
        """Without a vendor pricelist, Odoo buys at the price of the last confirmed purchase"""
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "order_line": [Command.create({"product_id": self.thread.id, "product_qty": 5, "price_unit": 2.5})],
            }
        )
        order.button_confirm()
        self.thread.seller_ids.unlink()
        wizard = self.env["mrp.bom.vendor.cost"].with_user(self.user).create({"bom_id": self.bom.id, "quantity": 10})
        line = wizard.line_ids.filtered(lambda line: line.product_id == self.thread)
        self.assertEqual(line.state, "last_purchase")
        self.assertEqual(line.partner_id, self.vendor)
        self.assertAlmostEqual(line.cost, 25)
        self.assertFalse(wizard.missing_vendor)

    def test_operations_and_byproducts(self):
        workcenter = self.env["mrp.workcenter"].create({"name": "Sewing", "costs_hour": 60})
        self.bom.operation_ids = [
            Command.create(
                {"name": "Sew", "workcenter_id": workcenter.id, "time_mode": "manual", "time_cycle_manual": 2}
            )
        ]
        scrap = self._product("Scrap")
        self.bom.byproduct_ids = [Command.create({"product_id": scrap.id, "product_qty": 1, "cost_share": 25})]
        result, lines = self._cost(self.bom, 10)
        self.assertAlmostEqual(lines["Sew - Sewing"]["cost"], 20)
        self.assertAlmostEqual(result["byproducts"], 251 * 0.25)
        self.assertAlmostEqual(result["total"], 251 * 0.75)
        # the operation cost follows the quantity
        self.assertAlmostEqual(self._cost(self.bom, 20)[1]["Sew - Sewing"]["cost"], 40)

    def test_subcontracting(self):
        if "subcontractor_ids" not in self.env["mrp.bom"]._fields:
            self.skipTest("mrp_subcontracting is not installed")
        self.shirt.seller_ids = [
            Command.create({"partner_id": self.vendor2.id, "price": 1.0}),
            Command.create({"partner_id": self.vendor.id, "price": 4.0}),
        ]
        self.bom.write({"type": "subcontract", "subcontractor_ids": [Command.set(self.vendor.ids)]})
        result, lines = self._cost(self.bom, 10)
        self.assertEqual(lines["Shirt"]["line_type"], "subcontract")
        self.assertAlmostEqual(lines["Shirt"]["cost"], 40)
        self.assertAlmostEqual(result["total"], 271)

    def test_variant(self):
        attribute = self.env["product.attribute"].create(
            {"name": "Size", "value_ids": [Command.create({"name": "S"}), Command.create({"name": "XL"})]}
        )
        template = self.env["product.template"].create(
            {
                "name": "Polo",
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids.ids)]})
                ],
            }
        )
        small, large = template.product_variant_ids
        bom = self._bom(small, [(self.fabric, 1), (self.fabric, 1)])
        bom.bom_line_ids[1].bom_product_template_attribute_value_ids = large.product_template_attribute_value_ids
        self.assertAlmostEqual(self._cost(bom, 1, product=small)[0]["total"], 10)
        self.assertAlmostEqual(self._cost(bom, 1, product=large)[0]["total"], 20)

    def test_other_company(self):
        """The vendor prices and the bills of materials of another company are not used"""
        company = self.env["res.company"].create({"name": "Other"})
        self.env["product.supplierinfo"].create(
            {
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.thread.product_tmpl_id.id,
                "price": 1.0,
                "company_id": company.id,
            }
        )
        self._bom(self.thread, [(self.label, 1)], company_id=company.id)
        lines = self._cost(self.bom, 1)[1]
        self.assertEqual(lines["Thread"]["state"], "no_vendor")

    def test_wizard(self):
        action = self.bom.with_user(self.user).action_vendor_cost()
        wizard = self.env["mrp.bom.vendor.cost"].with_user(self.user).with_context(**action["context"])
        with Form(wizard) as form:
            self.assertEqual(form.product_id, self.shirt)
            self.assertAlmostEqual(form.total_cost, 23.1)
            form.quantity = 50
            self.assertAlmostEqual(form.total_cost, 955)
        record = form.record
        self.assertAlmostEqual(record.unit_cost, 19.1)
        self.assertEqual(record.missing_vendor, "Thread")
        self.assertEqual(record.below_min, "Label")
        self.assertAlmostEqual(sum(record.line_ids.mapped("weight")), 1)
        rows = record.quantity_ids.sorted("quantity")
        self.assertEqual(rows.mapped("quantity"), [1, 10, 50, 100, 500])
        self.assertAlmostEqual(rows[1].total_cost, 231)
        self.assertEqual(rows.mapped("price_changes"), [False, "", "Fabric", "", ""])
        with self.assertRaises(UserError):
            record.action_set_standard_price()

    def test_max_quantities(self):
        with self.assertRaises(ValidationError):
            self.env["mrp.bom.vendor.cost"].create(
                {"bom_id": self.bom.id, "quantity_ids": [Command.create({"quantity": i + 1}) for i in range(13)]}
            )

    def test_set_cost(self):
        wizard = self.env["mrp.bom.vendor.cost"].with_user(self.manager).create({"bom_id": self.bom.id, "quantity": 50})
        self.assertAlmostEqual(self.shirt.standard_price, 7)
        wizard.action_set_standard_price()
        self.assertAlmostEqual(self.shirt.standard_price, 19.1)

    def test_set_cost_rights(self):
        """The rights on products are kept and a FIFO product is not changed by hand"""
        user = new_test_user(self.env, login="vendor_cost_mrp_only", groups="mrp.group_mrp_manager")
        wizard = self.env["mrp.bom.vendor.cost"].with_user(user).create({"bom_id": self.bom.id})
        self.assertFalse(wizard.can_set_cost)
        with self.assertRaises(UserError):
            wizard.action_set_standard_price()
        wizard = self.env["mrp.bom.vendor.cost"].with_user(self.manager).create({"bom_id": self.bom.id})
        self.assertTrue(wizard.can_set_cost)

    def test_set_zero_cost(self):
        bom = self._bom(self._product("Empty"), [(self._product("Free"), 1)])
        wizard = self.env["mrp.bom.vendor.cost"].with_user(self.manager).create({"bom_id": bom.id})
        with self.assertRaises(UserError):
            wizard.action_set_standard_price()

    def test_access(self):
        user = new_test_user(self.env, login="vendor_cost_none", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.env["mrp.bom.vendor.cost"].with_user(user).create({"bom_id": self.bom.id})
