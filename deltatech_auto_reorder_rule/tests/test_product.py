# ©  2023 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests.common import TransactionCase


class TestCreateRule(TransactionCase):
    def setUp(self):
        super().setUp()
        self.product = self.env["product.product"].create(
            {"name": "Test product", "type": "consu", "is_storable": True}
        )

    def test_create_rule(self):
        self.product.create_rule()
        self.assertTrue(self.product.orderpoint_ids)

    def test_create_product(self):
        product = self.env["product.product"].create({"name": "Test product", "type": "consu", "is_storable": True})
        self.assertTrue(product.orderpoint_ids)

    def test_dont_auto_create_rule_parameter(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("deltatech_auto_reorder_rule.dont_auto_create_rule", "False")
        product = self.env["product.product"].create({"name": "Rule on", "type": "consu", "is_storable": True})
        self.assertTrue(product.orderpoint_ids, "the value False must keep the automatic creation on")
        params.set_param("deltatech_auto_reorder_rule.dont_auto_create_rule", "True")
        product = self.env["product.product"].create({"name": "Rule off", "type": "consu", "is_storable": True})
        self.assertFalse(product.orderpoint_ids)
        product.create_rule()
        self.assertTrue(product.orderpoint_ids, "Create rule still works with the parameter on")

    def test_use_auto_instead_of_manual_rules_parameter(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules", "false")
        product = self.env["product.product"].create({"name": "Manual", "type": "consu", "is_storable": True})
        self.assertEqual(set(product.orderpoint_ids.mapped("trigger")), {"manual"})
        params.set_param("deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules", "True")
        product = self.env["product.product"].create({"name": "Auto", "type": "consu", "is_storable": True})
        self.assertEqual(set(product.orderpoint_ids.mapped("trigger")), {"auto"})
