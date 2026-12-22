from odoo.exceptions import ValidationError
from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPipelineFlow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, mail_notrack=False, tracking_disable=False))
        cls.team = cls.env["crm.team"].create({"name": "Flow Team"})
        Stage = cls.env["crm.stage"]
        cls.stage_new = Stage.create({"name": "Flow New", "sequence": 1, "team_ids": [(6, 0, cls.team.ids)]})
        cls.stage_qualified = Stage.create(
            {"name": "Flow Qualified", "sequence": 2, "team_ids": [(6, 0, cls.team.ids)]}
        )
        cls.stage_proposal = Stage.create({"name": "Flow Proposal", "sequence": 3, "team_ids": [(6, 0, cls.team.ids)]})
        cls.stage_won = Stage.create(
            {"name": "Flow Won", "sequence": 9, "is_won": True, "team_ids": [(6, 0, cls.team.ids)]}
        )
        cls.manager = new_test_user(
            cls.env, login="flow_manager", groups="sales_team.group_sale_manager", name="Flow Manager"
        )
        cls.salesman = new_test_user(
            cls.env, login="flow_salesman", groups="sales_team.group_sale_salesman", name="Flow Salesman"
        )
        cls.domain = [("team_id", "=", cls.team.id), ("type", "=", "opportunity")]

    def _lead(self, name, revenue=1000.0, user=None, stage=None):
        # Odoo folds the stage changes made in the creation transaction into the creation itself;
        # in real use creation and moves are separate requests, so flush the creation first.
        lead = self.env["crm.lead"].create(
            {
                "name": name,
                "type": "opportunity",
                "team_id": self.team.id,
                "user_id": (user or self.manager).id,
                "stage_id": (stage or self.stage_new).id,
                "expected_revenue": revenue,
            }
        )
        self.env.flush_all()
        self.env.cr.flush()
        return lead

    def _move(self, lead, *stages):
        for stage in stages:
            lead.write({"stage_id": stage.id})
            self.env.flush_all()
            self.env.cr.flush()  # runs the precommit hooks that write the tracking values

    def _flow(self, domain=None, user=None):
        Lead = self.env["crm.lead"].with_user(user) if user else self.env["crm.lead"]
        return Lead.get_pipeline_flow(domain if domain is not None else self.domain)

    @staticmethod
    def _links(flow):
        return {(link["source"], link["target"]): link for link in flow["links"]}

    @staticmethod
    def _key(stage):
        return f"stage_{stage.id}"

    def test_menu_and_view(self):
        """CA1: the Pipeline Flow menu opens a pipeline_flow view of crm.lead with default filters."""
        menu = self.env.ref("deltatech_crm_pipeline_flow.crm_pipeline_flow_menu")
        self.assertEqual(menu.parent_id, self.env.ref("crm.crm_menu_report"))
        action = menu.action
        self.assertEqual(action.res_model, "crm.lead")
        self.assertEqual(action.view_mode, "pipeline_flow")
        self.assertIn("search_default_filter_create_date", action.context)
        self.assertIn("search_default_filter_opportunity", action.context)
        views = self.env["crm.lead"].get_views([(action.view_id.id, "pipeline_flow")])
        self.assertIn("<pipeline_flow", views["views"]["pipeline_flow"]["arch"])

    def test_forward_path(self):
        """CA2: A → B → C (won) gives Created → A, A → B, B → C, each counted once."""
        lead = self._lead("Forward")
        self._move(lead, self.stage_qualified, self.stage_proposal, self.stage_won)
        flow = self._flow()
        links = self._links(flow)
        self.assertEqual(
            set(links),
            {
                ("created", self._key(self.stage_new)),
                (self._key(self.stage_new), self._key(self.stage_qualified)),
                (self._key(self.stage_qualified), self._key(self.stage_proposal)),
                (self._key(self.stage_proposal), self._key(self.stage_won)),
            },
        )
        for link in links.values():
            self.assertEqual(link["count"], 1)
            self.assertEqual(link["lead_ids"], lead.ids)
            self.assertFalse(link["backward"])
        self.assertEqual(flow["totals"]["won_count"], 1)
        won_node = next(node for node in flow["nodes"] if node["id"] == self._key(self.stage_won))
        self.assertEqual(won_node["kind"], "won")
        self.assertEqual(won_node["column"], max(node["column"] for node in flow["nodes"]))

    def test_never_moved(self):
        """CA2: an opportunity never moved goes straight from Created to its stage."""
        lead = self._lead("Still new")
        links = self._links(self._flow())
        self.assertEqual(list(links), [("created", self._key(self.stage_new))])
        self.assertEqual(links[("created", self._key(self.stage_new))]["lead_ids"], lead.ids)

    def test_lost(self):
        """CA3: a lost (archived) opportunity flows to Lost; an archived non-lost one is hidden."""
        lost = self._lead("Lost one")
        self._move(lost, self.stage_qualified)
        lost.action_set_lost()
        archived = self._lead("Archived, not lost", revenue=500.0)
        archived.write({"active": False, "probability": 30})
        self.env.flush_all()
        self.assertEqual(lost.won_status, "lost")
        self.assertNotEqual(archived.won_status, "lost")

        flow = self._flow()
        links = self._links(flow)
        self.assertEqual(links[(self._key(self.stage_qualified), "lost")]["lead_ids"], lost.ids)
        all_ids = {lead_id for link in flow["links"] for lead_id in link["lead_ids"]}
        self.assertNotIn(archived.id, all_ids)
        self.assertEqual(flow["totals"]["lost_count"], 1)
        self.assertEqual(flow["totals"]["count"], 1)

        # an explicit filter on "active" decides on its own
        flow_active = self._flow(self.domain + [("active", "=", True)])
        self.assertFalse(flow_active["links"])

    def test_backward(self):
        """CA4: a move back C → B is a backward link."""
        lead = self._lead("Rework")
        self._move(lead, self.stage_qualified, self.stage_proposal, self.stage_qualified)
        links = self._links(self._flow())
        back = links[(self._key(self.stage_proposal), self._key(self.stage_qualified))]
        self.assertTrue(back["backward"])
        self.assertFalse(links[(self._key(self.stage_qualified), self._key(self.stage_proposal))]["backward"])

    def test_count_and_value_totals(self):
        """CA5: links carry both the count and the summed expected revenue; totals split won/lost/open."""
        won = self._lead("Won", revenue=3000.0)
        self._move(won, self.stage_qualified, self.stage_won)
        lost = self._lead("Lost", revenue=2000.0)
        self._move(lost, self.stage_qualified)
        lost.action_set_lost()
        self._lead("Open", revenue=1000.0)
        flow = self._flow()
        link = self._links(flow)[("created", self._key(self.stage_new))]
        self.assertEqual(link["count"], 3)
        self.assertEqual(link["value"], 6000.0)
        qualified = self._links(flow)[(self._key(self.stage_new), self._key(self.stage_qualified))]
        self.assertEqual((qualified["count"], qualified["value"]), (2, 5000.0))
        totals = flow["totals"]
        self.assertEqual((totals["count"], totals["value"]), (3, 6000.0))
        self.assertEqual((totals["won_count"], totals["won_value"]), (1, 3000.0))
        self.assertEqual((totals["lost_count"], totals["lost_value"]), (1, 2000.0))
        self.assertEqual((totals["open_count"], totals["open_value"]), (1, 1000.0))
        new_node = next(node for node in flow["nodes"] if node["id"] == self._key(self.stage_new))
        self.assertEqual((new_node["open_count"], new_node["open_value"]), (1, 1000.0))

    def test_filter_and_record_rules(self):
        """CA6: the domain filters the paths; an own-documents salesman sees only their opportunities."""
        mine = self._lead("Salesman's", user=self.salesman)
        self._lead("Manager's", user=self.manager)
        flow = self._flow(self.domain + [("user_id", "=", self.salesman.id)])
        self.assertEqual(flow["totals"]["count"], 1)
        flow_salesman = self._flow(user=self.salesman)
        ids = {lead_id for link in flow_salesman["links"] for lead_id in link["lead_ids"]}
        self.assertEqual(ids, set(mine.ids))

    def test_drilldown_ids(self):
        """CA7: every link lists exactly the opportunities that followed it, lost ones included."""
        a = self._lead("A")
        b = self._lead("B")
        self._move(a, self.stage_qualified)
        self._move(b, self.stage_qualified)
        b.action_set_lost()
        link = self._links(self._flow())[(self._key(self.stage_new), self._key(self.stage_qualified))]
        self.assertEqual(sorted(link["lead_ids"]), sorted((a | b).ids))

    def test_empty(self):
        """CA8: no matching opportunity → empty result, so the view shows its help."""
        flow = self._flow([("id", "=", 0)])
        self.assertEqual(flow["totals"]["count"], 0)
        self.assertFalse(flow["nodes"])
        self.assertFalse(flow["links"])

    def test_view_validation(self):
        """The pipeline_flow arch accepts only its own attributes."""
        with self.assertRaises(ValidationError):
            self.env["ir.ui.view"].create(
                {
                    "name": "bad flow",
                    "model": "crm.lead",
                    "arch": '<pipeline_flow string="x" measure="other"/>',
                }
            )
