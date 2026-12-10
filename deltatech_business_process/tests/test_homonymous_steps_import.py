# © 2026 Deltatech
# See README.rst file on addons root folder for license details
"""Pași omonimi într-un proces: fiecare evaluare de test rămâne pe pasul ei (BUSINESS-015).

Numele pașilor nu sunt unice într-un proces, deci importul (wizardul JSON și
biblioteca de procese) trebuie să identifice pasul după cod, nu după nume.
"""

import base64
import json

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestHomonymousStepsImport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Tester omonime"})
        cls.area = cls.env["business.area"].create({"name": "Arie omonime", "responsible_id": cls.partner.id})
        cls.project = cls.env["business.project"].create({"name": "Proiect sursă", "customer_id": cls.partner.id})
        cls.process = cls.env["business.process"].create(
            {
                "name": "Proces cu pași omonimi",
                "code": "HOMO-001",
                "area_id": cls.area.id,
                "project_id": cls.project.id,
                "responsible_id": cls.partner.id,
                "customer_id": cls.partner.id,
            }
        )
        Step = cls.env["business.process.step"]
        cls.step_10 = Step.create(
            {"name": "Verificare", "sequence": 10, "description": "Prima", "process_id": cls.process.id}
        )
        cls.step_20 = Step.create(
            {"name": "Verificare", "sequence": 20, "description": "A doua", "process_id": cls.process.id}
        )
        cls.test = cls.env["business.process.test"].create(
            {"name": "UAT omonime", "process_id": cls.process.id, "scope": "user_acceptance", "state": "draft"}
        )
        StepTest = cls.env["business.process.step.test"]
        StepTest.create({"process_test_id": cls.test.id, "step_id": cls.step_10.id, "result": "passed"})
        StepTest.create({"process_test_id": cls.test.id, "step_id": cls.step_20.id, "result": "failed"})

    def _export_payload(self):
        wizard = (
            self.env["business.process.export"]
            .with_context(active_ids=self.process.ids, active_model="business.process")
            .create({"include_tests": True})
        )
        wizard.do_export()
        return json.loads(base64.b64decode(wizard.data_file).decode("utf-8"))

    def _import(self, payload, project):
        wizard = (
            self.env["business.process.import"]
            .with_context(active_ids=project.ids, active_model="business.project")
            .create({"name": "bp.json", "data_file": base64.b64encode(json.dumps(payload, default=str).encode())})
        )
        wizard.do_import()
        return self.env["business.process"].search(
            [("project_id", "=", project.id), ("code", "=", self.process.code)], limit=1
        )

    def _results_by_sequence(self, process):
        evaluations = self.env["business.process.step.test"].search([("process_id", "=", process.id)])
        return sorted((ev.step_id.sequence, ev.result) for ev in evaluations)

    def test_export_writes_step_code(self):
        test_steps = self._export_payload()["processes"][0]["tests"][0]["test_steps"]
        self.assertEqual({ts["step_code"] for ts in test_steps}, {self.step_10.code, self.step_20.code})

    def test_json_import_keeps_each_evaluation_on_its_step(self):
        payload = self._export_payload()
        target = self.env["business.project"].create({"name": "Proiect destinație", "customer_id": self.partner.id})
        process = self._import(payload, target)
        self.assertEqual(self._results_by_sequence(process), [(10, "passed"), (20, "failed")])

        # re-importul actualizează evaluările existente, nu le contopește într-una singură
        process = self._import(payload, target)
        self.assertEqual(self._results_by_sequence(process), [(10, "passed"), (20, "failed")])

    def test_json_import_legacy_ambiguous_name_raises(self):
        payload = self._export_payload()
        for test_step in payload["processes"][0]["tests"][0]["test_steps"]:
            test_step.pop("step_code")
        target = self.env["business.project"].create({"name": "Proiect legacy", "customer_id": self.partner.id})
        with self.assertRaises(UserError):
            self._import(payload, target)

    def _library_data(self, with_step_code=True):
        data = {
            "code": "HOMO-LIB-001",
            "name": "Proces bibliotecă cu pași omonimi",
            "area": "Arie omonime",
            "steps": [
                {"name": "Verificare", "code": "SRC-10", "sequence": 10, "description": "Prima"},
                {"name": "Verificare", "code": "SRC-20", "sequence": 20, "description": "A doua"},
            ],
            "tests": [
                {
                    "name": "UAT bibliotecă",
                    "scope": "user_acceptance",
                    "test_steps": [
                        {"step": "Verificare", "step_code": "SRC-10", "result": "passed"},
                        {"step": "Verificare", "step_code": "SRC-20", "result": "failed"},
                    ],
                }
            ],
        }
        if not with_step_code:
            for test_step in data["tests"][0]["test_steps"]:
                test_step.pop("step_code")
        return data

    def test_library_import_keeps_each_evaluation_on_its_step(self):
        library = self.env["business.process.library"]
        process = library._load_process(self._library_data(), project=self.project)
        self.assertEqual(self._results_by_sequence(process), [(10, "passed"), (20, "failed")])

    def test_library_import_legacy_ambiguous_name_raises(self):
        library = self.env["business.process.library"]
        with self.assertRaises(UserError):
            library._load_process(self._library_data(with_step_code=False), project=self.project)
