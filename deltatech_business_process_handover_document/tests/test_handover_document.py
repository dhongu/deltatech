# © 2025 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields as odoo_fields
from odoo.tests.common import TransactionCase


class TestHandoverDocument(TransactionCase):
    def setUp(self):
        super().setUp()
        # Minimal partner to use for M2O/M2M fields
        self.partner = self.env["res.partner"].search([], limit=1)
        if not self.partner:
            self.partner = self.env["res.partner"].create({"name": "Test Partner"})

        # Minimal business project
        self.project = self.env["business.project"].create(
            {
                "name": "Test Project",
                "customer_id": self.partner.id,
            }
        )
        self.area = self.env["business.area"].create(
            {
                "name": "ERP",
            }
        )

    def test_extended_fields_exist_and_types(self):
        Project = self.env["business.project"]
        f = Project._fields

        # Char fields
        self.assertIn("provider_company", f)
        self.assertIsInstance(f["provider_company"], odoo_fields.Char)

        self.assertIn("recipient_company", f)
        self.assertIsInstance(f["recipient_company"], odoo_fields.Char)

        # Many2one fields with domain to non-company partners
        self.assertIn("provider_representative", f)
        self.assertIsInstance(f["provider_representative"], odoo_fields.Many2one)
        # Domain may be stored as string or list; check semantic key
        self.assertIn("is_company", str(f["provider_representative"].domain))

        self.assertIn("recipient_representative", f)
        self.assertIsInstance(f["recipient_representative"], odoo_fields.Many2one)
        self.assertIn("is_company", str(f["recipient_representative"].domain))

        # Many2many tester fields to partners
        self.assertIn("provider_testers", f)
        self.assertIsInstance(f["provider_testers"], odoo_fields.Many2many)

        self.assertIn("recipient_testers", f)
        self.assertIsInstance(f["recipient_testers"], odoo_fields.Many2many)

        # One2many computed field to developments
        self.assertIn("development_ids", f)
        self.assertIsInstance(f["development_ids"], odoo_fields.One2many)

    def test_compute_development_ids_links_records(self):
        # Initially, no developments should be linked
        self.project._compute_development_ids()
        self.assertFalse(self.project.development_ids, "Expected no developments initially")

        # Create development linked to this project
        dev_type = self.env["business.development.type"].create({"name": "Backend"})
        dev = self.env["business.development"].create(
            {
                "name": "Add feature X",
                "type_id": dev_type.id,
                "project_id": self.project.id,
                "area_id": self.area.id,
            }
        )

        # Recompute and assert linkage
        self.project._compute_development_ids()
        self.assertIn(dev, self.project.development_ids)

    def test_handover_stage_filter(self):
        """handover_process_ids returns all processes when no stage is set, and
        only the matching processes (with their tests) when a stage is selected."""
        first = self.env.ref("deltatech_business_process.implementation_stage_first")
        second = self.env.ref("deltatech_business_process.implementation_stage_second")

        p_first = self.env["business.process"].create(
            {
                "name": "Proc First",
                "project_id": self.project.id,
                "area_id": self.area.id,
                "implementation_stage_id": first.id,
            }
        )
        p_second = self.env["business.process"].create(
            {
                "name": "Proc Second",
                "project_id": self.project.id,
                "area_id": self.area.id,
                "implementation_stage_id": second.id,
            }
        )
        p_none = self.env["business.process"].create(
            {"name": "Proc None", "project_id": self.project.id, "area_id": self.area.id}
        )

        # No filter -> every process is included (unchanged behaviour).
        self.project.handover_stage_id = False
        self.assertEqual(self.project.handover_process_ids, p_first + p_second + p_none)

        # Filter on "First stage" -> only that process.
        self.project.handover_stage_id = first
        self.assertEqual(self.project.handover_process_ids, p_first)

        # Filter on "Second stage" -> only that process.
        self.project.handover_stage_id = second
        self.assertEqual(self.project.handover_process_ids, p_second)

    def test_handover_development_filter(self):
        """Developments follow the stage filter through the process -> step ->
        development chain; with no filter all project developments are kept."""
        first = self.env.ref("deltatech_business_process.implementation_stage_first")
        second = self.env.ref("deltatech_business_process.implementation_stage_second")
        dev_type = self.env["business.development.type"].create({"name": "Backend"})

        p_first = self.env["business.process"].create(
            {
                "name": "Proc First",
                "project_id": self.project.id,
                "area_id": self.area.id,
                "implementation_stage_id": first.id,
            }
        )
        p_second = self.env["business.process"].create(
            {
                "name": "Proc Second",
                "project_id": self.project.id,
                "area_id": self.area.id,
                "implementation_stage_id": second.id,
            }
        )

        dev_first = self.env["business.development"].create(
            {"name": "Dev First", "type_id": dev_type.id, "area_id": self.area.id, "project_id": self.project.id}
        )
        self.env["business.process.step"].create(
            {"name": "Step First", "process_id": p_first.id, "development_ids": [(6, 0, dev_first.ids)]}
        )
        dev_second = self.env["business.development"].create(
            {"name": "Dev Second", "type_id": dev_type.id, "area_id": self.area.id, "project_id": self.project.id}
        )
        self.env["business.process.step"].create(
            {"name": "Step Second", "process_id": p_second.id, "development_ids": [(6, 0, dev_second.ids)]}
        )

        # No filter -> all project developments (unchanged behaviour).
        self.project.handover_stage_id = False
        self.project._compute_development_ids()
        self.assertIn(dev_first, self.project.handover_development_ids)
        self.assertIn(dev_second, self.project.handover_development_ids)

        # Filter on First stage -> only the development on that process' step.
        self.project.handover_stage_id = first
        self.assertEqual(self.project.handover_development_ids, dev_first)

    def _project_with_annexes(self, name):
        """Project with one process (Annex 1) and one development in production (Custom Developments)."""
        project = self.env["business.project"].create({"name": name, "customer_id": self.partner.id})
        self.env["business.process"].create(
            {"name": f"Process {name}", "project_id": project.id, "area_id": self.area.id}
        )
        dev_type = self.env["business.development.type"].create({"name": f"Type {name}"})
        self.env["business.development"].create(
            {
                "name": f"Development {name}",
                "code": f"DEV-{name}",
                "type_id": dev_type.id,
                "project_id": project.id,
                "area_id": self.area.id,
                "state": "production",
            }
        )
        return project

    def test_batch_report_annexes_per_project(self):
        """HANDOVER-001: printing several projects renders the annexes of each one, not only of the last."""
        project_a = self._project_with_annexes("Alpha")
        project_b = self._project_with_annexes("Beta")
        empty_project = self.env["business.project"].create({"name": "Empty", "customer_id": self.partner.id})
        report = "deltatech_business_process_handover_document.report_bp_document"
        for projects in (project_a | project_b | empty_project, empty_project | project_b | project_a):
            html = self.env["ir.actions.report"]._render_qweb_html(report, projects.ids)[0].decode()
            for name in ("Alpha", "Beta"):
                self.assertTrue(f"Process {name}" in html, f"Annex 1 of project {name} is missing")
                self.assertTrue(f"Development {name}" in html, f"Custom Developments of project {name} are missing")
            self.assertEqual(html.count("Handover Report for the Odoo System"), 3)
            self.assertEqual(html.count("Annex 1.</h6>"), 3)
            self.assertEqual(html.count("Custom Developments</h6>"), 3)

        html = self.env["ir.actions.report"]._render_qweb_html(report, project_a.ids)[0].decode()
        self.assertTrue("Process Alpha" in html, "Annex 1 of project Alpha is missing")
        self.assertFalse("Process Beta" in html, "Annex 1 of another project is printed")

    def test_report_action_available(self):
        # Ensure the report action defined by this module exists and can be retrieved
        action = self.env.ref("deltatech_business_process_handover_document.action_report_verbal_process")
        self.assertEqual(action.model, "business.project")
        # Smoke test: ask for the action dict; do not render the PDF to keep the test light
        action_dict = action.report_action(self.project)
        self.assertIsInstance(action_dict, dict)

    def test_report_render_html(self):
        """The handover document renders: attendees, the Annex 1 process table and
        the custom developments table, with values printed through t-out."""
        self.project.write(
            {
                "provider_company": "Provider SRL",
                "recipient_company": "Recipient SRL",
                "provider_testers": [(6, 0, self.partner.ids)],
            }
        )
        self.env["business.process"].create(
            {"name": "Proc Rendered", "project_id": self.project.id, "area_id": self.area.id}
        )
        dev_type = self.env["business.development.type"].create({"name": "Backend"})
        dev = self.env["business.development"].create(
            {
                "name": "Dev Rendered",
                "type_id": dev_type.id,
                "area_id": self.area.id,
                "project_id": self.project.id,
            }
        )
        dev.state = "production"
        self.project._compute_development_ids()
        html, _report_type = self.env["ir.actions.report"]._render_qweb_html(
            "deltatech_business_process_handover_document.action_report_verbal_process", self.project.ids
        )
        html = html.decode() if isinstance(html, bytes) else str(html)
        self.assertIn("Provider SRL", html)
        self.assertIn("Recipient SRL", html)
        self.assertIn("Proc Rendered", html)
        self.assertIn("Dev Rendered", html)

    def test_hide_development_duration(self):
        """The Duration column of the developments table follows the checkbox."""
        dev_type = self.env["business.development.type"].create({"name": "Backend"})
        dev = self.env["business.development"].create(
            {
                "name": "Dev Prod",
                "type_id": dev_type.id,
                "area_id": self.area.id,
                "project_id": self.project.id,
            }
        )
        dev.state = "production"
        self.project._compute_development_ids()
        report = "deltatech_business_process_handover_document.action_report_verbal_process"

        html = self.env["ir.actions.report"]._render_qweb_html(report, self.project.ids)[0].decode()
        self.assertIn("Duration", html)

        self.project.handover_hide_duration = True
        html = self.env["ir.actions.report"]._render_qweb_html(report, self.project.ids)[0].decode()
        self.assertNotIn("Duration", html)
        self.assertIn("Dev Prod", html)
