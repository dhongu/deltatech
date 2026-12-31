# © 2026 Deltatech
# See README.rst file on addons root folder for license details
"""The "Import from library" dialog opens with a translated title, also for non-admin users (#4374)."""

from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestImportLibraryTitle(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("ro_RO")
        cls.env["ir.module.module"]._load_module_terms(["deltatech_business_process"], ["ro_RO"], overwrite=True)
        cls.user = new_test_user(
            cls.env,
            login="bp_import_title_user",
            # importul scrie în proiect: îl rulează Admin procese, care nu e administrator de sistem
            groups="base.group_user,deltatech_business_process.group_business_process_manager",
        )
        cls.project = cls.env["business.project"].create({"name": "Import title project"})
        area = cls.env["business.area"].create({"name": "Import title area"})
        cls.process = cls.env["business.process"].create(
            {"name": "Import title process", "project_id": cls.project.id, "area_id": area.id}
        )

    def _run(self, xmlid, record, lang):
        action = self.env.ref(f"deltatech_business_process.{xmlid}")
        ctx = {"active_model": record._name, "active_id": record.id, "active_ids": record.ids, "lang": lang}
        return action.with_user(self.user).with_context(**ctx).run()

    def test_title_translated_for_non_admin(self):
        for xmlid, record in (
            ("action_open_process_library_from_project", self.project),
            ("action_open_process_library_from_process", self.process),
        ):
            with self.subTest(action=xmlid):
                self.assertFalse(self.user.has_group("base.group_system"))
                result_ro = self._run(xmlid, record, "ro_RO")
                self.assertEqual(result_ro["res_model"], "business.process.library.import.options")
                self.assertEqual(result_ro["name"], "Import din bibliotecă")
                result_en = self._run(xmlid, record, "en_US")
                self.assertEqual(result_en["name"], "Import from library")
