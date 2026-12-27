# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestVariantReference(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # the "Attributes & Variants" tab of the product form needs variants enabled
        cls.env.user.group_ids += cls.env.ref("product.group_product_variant")
        cls.env.company.variant_code_separator = "-"
        cls.sequence = cls.env["ir.sequence"].create({"name": "Variant Root", "prefix": "VR", "padding": 4})
        cls.category = cls.env["product.category"].create({"name": "Variant Ref", "sequence_id": cls.sequence.id})
        cls.color = cls._attribute("Ref Color", 1, {"Red": "RED", "Blue": "BLU"})
        cls.size = cls._attribute("Ref Size", 2, {"S": "S", "M": "M"})

    @classmethod
    def _attribute(cls, name, sequence, values, **kwargs):
        return cls.env["product.attribute"].create(
            {
                "name": name,
                "sequence": sequence,
                "use_in_reference": True,
                "value_ids": [Command.create({"name": n, "reference_code": c}) for n, c in values.items()],
                **kwargs,
            }
        )

    def _line(self, attribute, count=None):
        return Command.create(
            {"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids[:count].ids)]}
        )

    def _template(self, root="TS", attributes=None, **vals):
        attributes = self.color + self.size if attributes is None else attributes
        return self.env["product.template"].create(
            {
                "name": "T-Shirt",
                "categ_id": self.category.id,
                "reference_root": root,
                "attribute_line_ids": [self._line(a) for a in attributes],
                **vals,
            }
        )

    def _codes(self, template):
        return sorted(code or "" for code in template.product_variant_ids.mapped("default_code"))

    def _wizard(self, template):
        action = template.action_recalculate_variant_reference()
        return self.env["variant.reference.wizard"].browse(action["res_id"])

    def test_new_variants(self):
        number = self.sequence.number_next_actual
        template = self._template()
        self.assertEqual(self._codes(template), ["TS-BLU-M", "TS-BLU-S", "TS-RED-M", "TS-RED-S"])
        self.assertEqual(self.sequence.number_next_actual, number, "the category sequence is not consumed")

    def test_variants_added_later(self):
        template = self._template()
        manual = template.product_variant_ids[0]
        manual.default_code = "HAND-1"
        value = self.env["product.attribute.value"].create(
            {"name": "L", "attribute_id": self.size.id, "reference_code": "L"}
        )
        line = template.attribute_line_ids.filtered(lambda x: x.attribute_id == self.size)
        line.value_ids = [Command.link(value.id)]
        codes = self._codes(template)
        self.assertEqual(len(codes), 6)
        self.assertIn("HAND-1", codes)
        self.assertIn("TS-RED-L", codes)
        self.assertIn("TS-BLU-L", codes)

    def test_attribute_added_later(self):
        template = self._template(attributes=self.color)
        template.attribute_line_ids = [self._line(self.size)]
        self.assertEqual(self._codes(template), ["TS-BLU-M", "TS-BLU-S", "TS-RED-M", "TS-RED-S"])

    def test_order_and_codes_change_only_on_request(self):
        template = self._template()
        before = self._codes(template)
        self.size.sequence = 0
        self.color.value_ids.filtered(lambda v: v.name == "Red").reference_code = "R"
        self.env.company.variant_code_separator = "."
        self.assertEqual(self._codes(template), before)
        self.assertIn("4", template.variant_reference_warning)

        wizard = self._wizard(template)
        self.assertEqual(set(wizard.line_ids.mapped("state")), {"change"})
        wizard.action_apply()
        self.assertEqual(self._codes(template), ["TS.M.BLU", "TS.M.R", "TS.S.BLU", "TS.S.R"])
        self.assertIn("TS-RED-S → TS.S.R", " ".join(template.message_ids.mapped("body")))

    def test_manual_reference_kept(self):
        template = self._template()
        manual = template.product_variant_ids.filtered(lambda p: p.default_code == "TS-RED-S")
        manual.default_code = "HAND-1"
        template.reference_root = "NEW"
        self.assertIn("HAND-1", self._codes(template))
        wizard = self._wizard(template)
        line = wizard.line_ids.filtered(lambda x: x.product_id == manual)
        self.assertEqual(line.state, "manual")
        self.assertFalse(line.apply)
        wizard.action_apply()
        self.assertEqual(manual.default_code, "HAND-1")
        self.assertEqual(self._codes(template), ["HAND-1", "NEW-BLU-M", "NEW-BLU-S", "NEW-RED-M"])

        # ticked by the user, the manual reference is replaced
        wizard = self._wizard(template)
        wizard.line_ids.filtered(lambda x: x.product_id == manual).apply = True
        wizard.action_apply()
        self.assertEqual(manual.default_code, "NEW-RED-S")

    def test_existing_product_gets_root(self):
        template = self.env["product.template"].create({"name": "Old", "categ_id": self.category.id})
        code = template.default_code
        self.assertTrue(code)
        template.reference_root = "OLD"
        self.assertEqual(template.default_code, code)
        self.assertEqual(self._wizard(template).line_ids.state, "manual")

    def test_value_without_code(self):
        self.color.value_ids.filtered(lambda v: v.name == "Red").reference_code = False
        template = self._template()
        self.assertEqual(self._codes(template), ["", "", "TS-BLU-M", "TS-BLU-S"])
        self.assertIn("Ref Color: Red", template.variant_reference_warning)
        wizard = self._wizard(template)
        line = wizard.line_ids.filtered(lambda x: x.state == "missing_code")[:1]
        line.apply = True
        with self.assertRaisesRegex(UserError, "Ref Color: Red"):
            wizard.action_apply()

    def test_duplicates(self):
        self.color.value_ids.reference_code = "X"
        template = self._template()
        self.assertEqual(self._codes(template), ["", "", "", ""])
        self.assertIn("TS-X-S", template.variant_reference_warning)
        wizard = self._wizard(template)
        wizard.line_ids.apply = True
        with self.assertRaisesRegex(UserError, "TS-X-"):
            wizard.action_apply()

    def test_duplicate_with_other_product(self):
        self.env["product.product"].create({"name": "Other", "default_code": "TS-RED-S"})
        template = self._template()
        self.assertEqual(self._codes(template), ["", "TS-BLU-M", "TS-BLU-S", "TS-RED-M"])

    def test_archived_code_with_unique_code_module(self):
        group = "deltatech_product_unique_code.group_product_duplicate_code"
        if not self.env.ref(group, raise_if_not_found=False):
            self.skipTest("deltatech_product_unique_code is not installed")
        self.env.user.group_ids -= self.env.ref(group)
        self.env["product.product"].create({"name": "Old", "default_code": "TS-RED-S", "active": False})
        template = self._template()
        self.assertEqual(self._codes(template), ["", "TS-BLU-M", "TS-BLU-S", "TS-RED-M"])

    def test_swap_references(self):
        template = self._template(attributes=self.color)
        red, blue = self.color.value_ids
        red.reference_code, blue.reference_code = "BLU", "RED"
        self._wizard(template).action_apply()
        codes = {p.product_template_attribute_value_ids.name: p.default_code for p in template.product_variant_ids}
        self.assertEqual(codes, {"Red": "TS-BLU", "Blue": "TS-RED"})

    def test_ignored_attributes(self):
        note = self._attribute("Ref Note", 0, {"Gift": "GIFT"}, create_variant="no_variant")
        brand = self._attribute("Ref Brand", 3, {"Acme": "ACME"})
        brand.use_in_reference = False
        template = self._template(attributes=self.color + note + brand)
        self.assertEqual(self._codes(template), ["TS-BLU", "TS-RED"])

    def test_no_separator_and_dynamic(self):
        self.env.company.variant_code_separator = "none"
        model = self._attribute("Ref Model", 1, {"A": "A", "B": "B"}, create_variant="dynamic")
        template = self._template(attributes=model)
        variant = template._create_product_variant(template.attribute_line_ids.product_template_value_ids[0])
        self.assertEqual(variant.default_code, "TSA")

    def test_without_root_uses_sequence(self):
        template = self.env["product.template"].create({"name": "Plain", "categ_id": self.category.id})
        self.assertTrue(template.default_code.startswith("VR"))

    def test_typed_reference_wins(self):
        template = self._template(attributes=self.env["product.attribute"], default_code="IMPORTED")
        self.assertEqual(template.default_code, "IMPORTED")
        variant = self.env["product.product"].create(
            {"product_tmpl_id": template.id, "default_code": "X1", "active": False}
        )
        self.assertEqual(variant.default_code, "X1")

    def test_generate_root_and_force_code(self):
        template = self._template(root=False)
        template.action_generate_reference_root()
        self.assertTrue(template.reference_root.startswith("VR"))
        self._wizard(template)
        with self.assertRaises(UserError):
            template.force_new_code()
        with self.assertRaises(UserError):
            template.product_variant_ids[:1].force_new_code()

    def test_barcode(self):
        self.category.generate_barcode = True
        template = self._template()
        barcodes = template.product_variant_ids.mapped("barcode")
        self.assertEqual(len(set(barcodes)), 4)

    def test_views(self):
        template = self._template()
        with Form(template) as form:
            form.reference_root = "F"
        with Form(self.color) as form:
            form.use_in_reference = True
