# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestBomFormula(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.ref("base.group_user").write(
            {"implied_ids": [Command.link(cls.env.ref("product.group_product_variant").id)]}
        )

        cls.attr_finish = cls.env["product.attribute"].create(
            {
                "name": "Finish",
                "create_variant": "always",
                "value_ids": [
                    Command.create({"name": "Galvanized"}),
                    Command.create({"name": "Painted"}),
                ],
            }
        )
        cls.attr_width = cls.env["product.attribute"].create(
            {
                "name": "Width",
                "create_variant": "always",
                "value_ids": [
                    Command.create({"name": "1000 mm", "numeric_value": 1000.0}),
                    Command.create({"name": "1250 mm", "numeric_value": 1250.0}),
                ],
            }
        )

        cls.template = cls.env["product.template"].create(
            {
                "name": "Configured Panel",
                "is_storable": True,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": cls.attr_finish.id,
                            "value_ids": [Command.set(cls.attr_finish.value_ids.ids)],
                        }
                    ),
                    Command.create(
                        {
                            "attribute_id": cls.attr_width.id,
                            "value_ids": [Command.set(cls.attr_width.value_ids.ids)],
                        }
                    ),
                ],
            }
        )
        cls.sheet = cls.env["product.product"].create({"name": "Steel Sheet", "is_storable": True})
        cls.zinc = cls.env["product.product"].create({"name": "Zinc", "is_storable": True})

        cls.bom = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.template.id,
                "product_qty": 1.0,
                "type": "normal",
                "bom_line_ids": [
                    Command.create(
                        {
                            "product_id": cls.sheet.id,
                            "product_qty": 1.0,
                            "qty_formula": "num['width'] / 1000",
                        }
                    ),
                    Command.create(
                        {
                            "product_id": cls.zinc.id,
                            "product_qty": 1.0,
                            "qty_formula": "0.8 if attr['finish'] == 'galvanized' else 0.1",
                        }
                    ),
                ],
            }
        )

    def _get_variant(self, finish, width):
        finish_value = self.attr_finish.value_ids.filtered(lambda v, n=finish: v.name == n)
        width_value = self.attr_width.value_ids.filtered(lambda v, n=width: v.name == n)
        ptav = self.template.attribute_line_ids.product_template_value_ids.filtered(
            lambda v, f=finish_value, w=width_value: v.product_attribute_value_id in (f | w)
        )
        return self.template._get_variant_for_combination(ptav)

    def _exploded_quantities(self, variant, quantity=1.0):
        _boms, lines = self.bom.explode(variant, quantity)
        return {line.product_id: values["qty"] for line, values in lines}

    def test_attribute_codes_are_generated(self):
        self.assertEqual(self.attr_finish.code, "finish")
        self.assertEqual(self.attr_width.code, "width")
        galvanized = self.attr_finish.value_ids.filtered(lambda v: v.name == "Galvanized")
        self.assertEqual(galvanized.code, "galvanized")

    def test_duplicate_attribute_code_is_suffixed(self):
        other = self.env["product.attribute"].create({"name": "Finish"})
        self.assertEqual(other.code, "finish_2")

    def test_numeric_formula(self):
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))
        self.assertAlmostEqual(quantities[self.sheet], 1.25)

    def test_discrete_formula(self):
        galvanized = self._exploded_quantities(self._get_variant("Galvanized", "1000 mm"))
        painted = self._exploded_quantities(self._get_variant("Painted", "1000 mm"))
        self.assertAlmostEqual(galvanized[self.zinc], 0.8)
        self.assertAlmostEqual(painted[self.zinc], 0.1)

    def test_formula_scales_with_produced_quantity(self):
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"), quantity=4.0)
        self.assertAlmostEqual(quantities[self.sheet], 5.0)

    def test_line_without_formula_keeps_its_quantity(self):
        self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.sheet).qty_formula = False
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))
        self.assertAlmostEqual(quantities[self.sheet], 1.0)

    def test_formula_uses_line_quantity(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.sheet)
        line.write({"product_qty": 3.0, "qty_formula": "qty * num['width'] / 1000"})
        quantities = self._exploded_quantities(self._get_variant("Painted", "1000 mm"))
        self.assertAlmostEqual(quantities[self.sheet], 3.0)

    def test_unknown_attribute_code_is_rejected_on_save(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc)
        # The message must name the missing code: safe_eval hides the original KeyError behind
        # a ValueError, so the dedicated branch is easy to break without noticing.
        with self.assertRaisesRegex(ValidationError, "thickness"):
            line.qty_formula = "num['thickness'] * 2"

    def test_syntax_error_is_rejected_on_save(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc)
        with self.assertRaises(ValidationError):
            line.qty_formula = "num['width'] *"

    def test_negative_quantity_is_rejected(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc)
        with self.assertRaises(ValidationError):
            line.qty_formula = "-1"

    def test_non_numeric_result_is_rejected(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc)
        with self.assertRaises(ValidationError):
            line.qty_formula = "attr['finish']"

    def test_formula_cannot_reach_the_environment(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc)
        with self.assertRaises(ValidationError):
            line.qty_formula = "self.env['res.users'].search([])"

    def test_nested_bom_uses_the_root_configuration(self):
        semi_finished = self.env["product.product"].create({"name": "Frame", "is_storable": True})
        # A kit bill of material is refused on a product that has a reordering rule, and other
        # modules of the suite create one automatically for every new product. The rule is
        # irrelevant here, so it is dropped rather than worked around.
        self.env["stock.warehouse.orderpoint"].search([("product_id", "=", semi_finished.id)]).unlink()
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": semi_finished.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "phantom",
                "bom_line_ids": [
                    Command.create(
                        {
                            "product_id": self.zinc.id,
                            "product_qty": 1.0,
                            "qty_formula": "num['width'] / 500",
                        }
                    )
                ],
            }
        )
        self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc).unlink()
        self.env["mrp.bom.line"].create(
            {
                "bom_id": self.bom.id,
                "product_id": semi_finished.id,
                "product_qty": 1.0,
            }
        )
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))
        # The kit line carries no formula, the nested line reads the width of the root variant.
        self.assertAlmostEqual(quantities[self.zinc], 2.5)

    def _create_frame_kit(self, qty_formula):
        """Return a semi-finished product without attributes, with a kit bill of the given formula."""
        frame = self.env["product.product"].create({"name": "Frame", "is_storable": True})
        self.env["stock.warehouse.orderpoint"].search([("product_id", "=", frame.id)]).unlink()
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": frame.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "phantom",
                "bom_line_ids": [
                    Command.create({"product_id": self.zinc.id, "product_qty": 1.0, "qty_formula": qty_formula})
                ],
            }
        )
        self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.zinc).unlink()
        self.env["mrp.bom.line"].create({"bom_id": self.bom.id, "product_id": frame.id, "product_qty": 1.0})
        return frame

    def test_inherited_reciprocal_formula_is_saved(self):
        # The frame carries no width: on save the root width is unknown and stands at 0, which
        # must not reject a formula dividing by it (#3983).
        self._create_frame_kit("ceil(2500 / num['width'])")
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))
        self.assertAlmostEqual(quantities[self.zinc], 2.0)

    def test_inherited_value_read_with_get_is_saved(self):
        self._create_frame_kit("1250 / num.get('width', 0)")
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))
        self.assertAlmostEqual(quantities[self.zinc], 1.0)

    def test_non_literal_key_is_treated_as_inherited(self):
        # The code cannot be resolved without evaluating the formula, so it may be inherited.
        self._create_frame_kit("[1250 / num[code] for code in ['width']][0]")
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))
        self.assertAlmostEqual(quantities[self.zinc], 1.0)

    def test_own_attribute_read_with_get_is_checked_on_save(self):
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.sheet)
        with self.assertRaisesRegex(ValidationError, "division by zero"):
            line.qty_formula = "1 / (num.get('width', 0) - 1000)"

    def test_inherited_formula_with_unknown_code_is_rejected(self):
        with self.assertRaisesRegex(ValidationError, "thickness"):
            self._create_frame_kit("num['width'] / num['thickness']")

    def test_inherited_formula_invalid_for_a_variant_is_reported_on_explosion(self):
        self._create_frame_kit("num['width'] - 2000")
        with self.assertRaisesRegex(ValidationError, "negative"):
            self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"))

    def test_division_by_zero_on_own_attribute_is_rejected_on_save(self):
        # The width is a characteristic of the product of the bill, so its sample value is real.
        line = self.bom.bom_line_ids.filtered(lambda line: line.product_id == self.sheet)
        with self.assertRaisesRegex(ValidationError, "division by zero"):
            line.qty_formula = "1 / (num['width'] - 1000)"

    def test_manufacturing_order_uses_the_formula(self):
        variant = self._get_variant("Galvanized", "1250 mm")
        production = self.env["mrp.production"].create(
            {
                "product_id": variant.id,
                "bom_id": self.bom.id,
                "product_qty": 2.0,
            }
        )
        quantities = {move.product_id: move.product_uom_qty for move in production.move_raw_ids}
        self.assertAlmostEqual(quantities[self.sheet], 2.5)
        self.assertAlmostEqual(quantities[self.zinc], 1.6)

    def test_formula_only_on_nested_kit_is_applied(self):
        # Issues #3399 and #3982: no line of the root bill carries a formula, only the nested kit does.
        kit = self.env["product.product"].create({"name": "Kit", "is_storable": True})
        sub_kit = self.env["product.product"].create({"name": "Sub Kit", "is_storable": True})
        self.env["stock.warehouse.orderpoint"].search([("product_id", "in", (kit | sub_kit).ids)]).unlink()
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": sub_kit.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "phantom",
                "bom_line_ids": [
                    Command.create({"product_id": self.zinc.id, "product_qty": 1.0, "qty_formula": "qty * 2"})
                ],
            }
        )
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": kit.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "phantom",
                "bom_line_ids": [Command.create({"product_id": sub_kit.id, "product_qty": 1.0})],
            }
        )
        self.bom.bom_line_ids.unlink()
        self.env["mrp.bom.line"].create({"bom_id": self.bom.id, "product_id": kit.id, "product_qty": 1.0})
        quantities = self._exploded_quantities(self._get_variant("Galvanized", "1250 mm"), quantity=3.0)
        # Two kit levels without formula, then qty * 2 on the component: 3 * 1 * 1 * 2.
        self.assertAlmostEqual(quantities[self.zinc], 6.0)

    def test_identity_formula_on_root_line_changes_nothing(self):
        # Issue #3982: an identity formula on the root kit line must not change the nested
        # component, so both explosions read the formula of the nested kit bill.
        kit = self.env["product.product"].create({"name": "Kit", "is_storable": True})
        self.env["stock.warehouse.orderpoint"].search([("product_id", "=", kit.id)]).unlink()
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": kit.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "phantom",
                "bom_line_ids": [
                    Command.create(
                        {"product_id": self.zinc.id, "product_qty": 1.0, "qty_formula": "num['width'] / 500"}
                    )
                ],
            }
        )
        self.bom.bom_line_ids.unlink()
        root_line = self.env["mrp.bom.line"].create({"bom_id": self.bom.id, "product_id": kit.id, "product_qty": 1.0})
        variant = self._get_variant("Galvanized", "1250 mm")
        without_formula = self._exploded_quantities(variant)
        root_line.qty_formula = "qty"
        with_identity_formula = self._exploded_quantities(variant)
        self.assertAlmostEqual(without_formula[self.zinc], 2.5)
        self.assertAlmostEqual(with_identity_formula[self.zinc], without_formula[self.zinc])
