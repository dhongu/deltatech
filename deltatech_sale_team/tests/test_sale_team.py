from odoo.tests.common import TransactionCase


class TestCrmTeamAndSaleOrder(TransactionCase):
    def setUp(self):
        super().setUp()

        # Create a test warehouse
        self.warehouse = self.env["stock.warehouse"].create({"name": "Test Warehouse", "code": "TW"})

        # Create a CRM team
        self.crm_team = self.env["crm.team"].create(
            {
                "name": "Test Sales Team",
                "team_type": "sales",
                "warehouse_id": self.warehouse.id,
            }
        )

        # Create a test partner
        self.partner = self.env["res.partner"].create({"name": "Test Partner"})

        # Create a sale order
        self.sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "team_id": self.crm_team.id,
            }
        )

    def test_team_type_and_warehouse(self):
        # Check CRM team creation and default values
        self.assertEqual(self.crm_team.team_type, "sales", "Default team type should be 'sales'")
        self.assertEqual(self.crm_team.warehouse_id, self.warehouse, "The warehouse should be assigned correctly")

    def test_onchange_team_id(self):
        # Check if the onchange method correctly updates the warehouse
        self.sale_order.on_change_team_id()
        self.assertEqual(
            self.sale_order.warehouse_id,
            self.crm_team.warehouse_id,
            "The warehouse should match the CRM team's warehouse",
        )

    def test_action_sale_order_button(self):
        # Check the action_sale_order_button method
        action = self.crm_team.action_sale_order_button()
        self.assertEqual(action["domain"], [("state", "=", "sent")], "The domain should filter by sent quotations")
        self.assertEqual(
            action["context"]["search_default_team_id"],
            [self.crm_team.id],
            "The context should set the default team ID",
        )

    def test_show_products(self):
        # Check the show_products method
        action = self.crm_team.show_products()
        self.assertEqual(action["context"]["warehouse"], self.warehouse.id, "The context should set the warehouse ID")
        self.assertEqual(
            action["context"]["search_default_real_stock_available"],
            1,
            "The context should enable the real stock available filter",
        )

    def test_show_validated_quotations(self):
        # Check the show_validated_quotations method
        action = self.crm_team.show_validated_quotations()
        self.assertEqual(action["domain"], [("state", "=", "sent")], "The domain should filter by sent quotations")
        self.assertEqual(
            action["context"]["search_default_team_id"],
            [self.crm_team.id],
            "The context should set the default team ID",
        )
        self.assertEqual(
            action["context"]["default_team_id"], self.crm_team.id, "The context should set the default team ID"
        )


class TestAllLeadsImpliedGroups(TransactionCase):
    def test_all_leads_keeps_standard_implied_groups(self):
        all_leads = self.env.ref("sales_team.group_sale_salesman_all_leads")
        salesman = self.env.ref("sales_team.group_sale_salesman")
        manager = self.env.ref("deltatech_sale_team.group_sale_team_manager")
        self.assertIn(salesman, all_leads.implied_ids)
        self.assertIn(manager, all_leads.implied_ids)

    def test_migration_restores_implied_group(self):
        import importlib.util
        import os

        all_leads = self.env.ref("sales_team.group_sale_salesman_all_leads")
        salesman = self.env.ref("sales_team.group_sale_salesman")
        all_leads.implied_ids = [(3, salesman.id)]
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "migrations", "19.0.1.0.6", "post-migration.py")
        spec = importlib.util.spec_from_file_location("mig", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.env.flush_all()
        mod.migrate(self.env.cr, "19.0.1.0.5")
        all_leads.invalidate_recordset()
        self.assertIn(salesman, all_leads.implied_ids)


class TestPersonalPartnerRule(TransactionCase):
    def test_follower_branch_uses_partners(self):
        rule = self.env.ref("deltatech_sale_team.res_partner_personal_rule")
        self.assertIn("message_partner_ids", rule.domain_force)
        self.assertNotIn("message_follower_ids", rule.domain_force)

    def test_salesman_sees_followed_partner(self):
        salesman = self.env["res.users"].create(
            {
                "name": "Follower Salesman",
                "login": "follower_salesman",
                "group_ids": [(6, 0, [self.env.ref("sales_team.group_sale_salesman").id])],
            }
        )
        other = self.env["res.users"].create({"name": "Other Salesman", "login": "other_salesman"})
        followed = self.env["res.partner"].create({"name": "Followed", "user_id": other.id})
        not_followed = self.env["res.partner"].create({"name": "Not followed", "user_id": other.id})
        followed.message_subscribe(partner_ids=salesman.partner_id.ids)
        visible = self.env["res.partner"].with_user(salesman).search([("id", "in", (followed | not_followed).ids)])
        self.assertEqual(visible, followed)

    def test_migration_rewrites_rule(self):
        import importlib.util
        import os

        rule = self.env.ref("deltatech_sale_team.res_partner_personal_rule")
        rule.domain_force = rule.domain_force.replace("message_partner_ids", "message_follower_ids")
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "migrations", "19.0.1.0.7", "post-migration.py")
        spec = importlib.util.spec_from_file_location("mig", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.env.flush_all()
        mod.migrate(self.env.cr, "19.0.1.0.6")
        rule.invalidate_recordset()
        self.assertIn("message_partner_ids", rule.domain_force)
