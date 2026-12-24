# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestStepWizardValidate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Export = cls.env["base.language.export"]
        cls.partner_model = cls.env["ir.model"]._get("res.partner")

    def test_valid_step_passes_without_writing(self):
        """CA5: the step method runs on the typed values; nothing is created."""
        count = self.Export.search_count([])
        result = self.Export.step_wizard_validate(
            "_step_validate_export_scope",
            {
                "export_type": "model",
                "model_id": self.partner_model.id,
                "domain": "[('is_company', '=', True)]",
                "lang": "__new__",
                "format": "po",
            },
        )
        self.assertTrue(result)
        self.assertEqual(self.Export.search_count([]), count)

    def test_invalid_step_is_refused(self):
        """CA5, CA11: a UserError of the step method blocks the step."""
        with self.assertRaises(UserError):
            self.Export.step_wizard_validate(
                "_step_validate_export_scope",
                {
                    "export_type": "model",
                    "model_id": self.partner_model.id,
                    "domain": "[('no_such_field', '=', 1)]",
                },
            )

    def test_existing_record_uses_saved_values(self):
        """CA5: on a saved wizard the missing values come from the record."""
        wizard = self.Export.create(
            {"export_type": "model", "model_id": self.partner_model.id, "lang": "__new__", "format": "po"}
        )
        with self.assertRaises(UserError):
            wizard.step_wizard_validate("_step_validate_export_scope", {"domain": "[('no_such_field', '=', 1)]"})
        self.assertTrue(wizard.step_wizard_validate("_step_validate_export_scope", {"domain": "[]"}))
        self.assertEqual(wizard.domain, "[]", "the values sent are not written")

    def test_method_prefix_is_required(self):
        """CA6: only methods named _step_validate_* can be called."""
        for method in ("act_getfile", "unlink", "_step_validate_missing", "", None):
            with self.subTest(method=method), self.assertRaises(AccessError):
                self.Export.step_wizard_validate(method, {})

    def test_non_transient_model_is_refused(self):
        """CA6: regular models are refused."""
        with self.assertRaises(AccessError):
            self.env["res.partner"].step_wizard_validate("_step_validate_export_scope", {})
