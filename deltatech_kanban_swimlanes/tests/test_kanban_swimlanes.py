# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestKanbanSwimlanes(HttpCase):
    """Swimlanes on a plain kanban of contacts: lanes by country, columns by address type.

    The module depends on ``web`` only, so the test builds its own kanban (``res.partner``,
    ``default_group_by="type"``) and search view instead of relying on a business app.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.france = env.ref("base.fr")
        cls.romania = env.ref("base.ro")
        partners = env["res.partner"]
        for name, country, ptype in [
            ("Swim C1", cls.france, "contact"),
            ("Swim C2", cls.france, "other"),
            ("Swim R1", cls.romania, "contact"),
            ("Swim R2", cls.romania, "other"),
        ]:
            partners |= partners.create({"name": name, "country_id": country.id, "type": ptype, "ref": "SWIM"})
        cls.partners = partners
        kanban = env["ir.ui.view"].create(
            {
                "name": "swimlane test kanban",
                "model": "res.partner",
                "type": "kanban",
                "arch": """
                    <kanban default_group_by="type" quick_create="1">
                        <templates>
                            <t t-name="card"><field name="name"/></t>
                        </templates>
                    </kanban>""",
            }
        )
        search = env["ir.ui.view"].create(
            {
                "name": "swimlane test search",
                "model": "res.partner",
                "type": "search",
                "arch": """
                    <search>
                        <field name="name"/>
                        <filter name="group_country" string="Country" context="{'group_by': 'country_id'}"/>
                        <filter name="group_type" string="Address Type" context="{'group_by': 'type'}"/>
                        <filter name="group_create" string="Created on" context="{'group_by': 'create_date'}"/>
                    </search>""",
            }
        )
        env["ir.actions.act_window"].create(
            {
                "name": "Swimlane test",
                "res_model": "res.partner",
                "view_mode": "kanban",
                "view_id": kanban.id,
                "search_view_id": search.id,
                "domain": "[('ref', '=', 'SWIM')]",
                "context": "{'default_ref': 'SWIM'}",
                "path": "deltatech-swimlanes-tour",
            }
        )

    def test_swimlanes_tour(self):
        """CA1–CA6: lanes from Group By, one level unchanged, folding, drag and drop, quick create, reset."""
        self.start_tour("/odoo/deltatech-swimlanes-tour", "deltatech_kanban_swimlanes_tour", login="admin")
        moved = self.partners.filtered(lambda p: p.name == "Swim C1")
        # CA4: the column field changed, the lane field did not
        self.assertEqual(moved.type, "other")
        self.assertEqual(moved.country_id, self.france)
        # CA5: the quick-created card got both the lane and the column value
        created = self.env["res.partner"].search([("name", "=", "Swim New")])
        self.assertEqual(len(created), 1)
        self.assertEqual(created.country_id, self.romania)
        self.assertEqual(created.type, "contact")
