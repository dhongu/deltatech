# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestRoTerm(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("ro_RO")
        cls.Module = cls.env["ir.module.module"]
        cls.Module._load_module_terms(["deltatech_vehicle_fitment"], ["ro_RO"], overwrite=True)

    def _brand_model_name(self):
        return self.env["ir.model"]._get("vehicle.brand").with_context(lang="ro_RO").name

    def _brand_action_help(self):
        action = self.env.ref("deltatech_vehicle_fitment.action_vehicle_brand")
        return action.with_context(lang="ro_RO").help or ""

    def _set_term(self, term):
        self.env["res.config.settings"].create({"vehicle_ro_term": term}).execute()
        self.env.invalidate_all()

    def test_default_utilaj(self):
        self.assertEqual(self.Module._vehicle_ro_term(), "utilaj")
        self.assertEqual(self._brand_model_name(), "Marcă utilaj")

    def test_switch_to_vehicul_and_back(self):
        self._set_term("vehicul")
        self.assertEqual(self._brand_model_name(), "Marcă vehicul")
        self.assertIn("marcă de vehicul", self._brand_action_help())
        self._set_term("utilaj")
        self.assertEqual(self._brand_model_name(), "Marcă utilaj")
        self.assertIn("marcă de utilaj", self._brand_action_help())

    def test_vehicul_kept_on_module_update(self):
        """A module update reloads ro.po; the chosen variant must win, with or without --i18n-overwrite."""
        self._set_term("vehicul")
        for overwrite in (False, True):
            self.Module._load_module_terms(["deltatech_vehicle_fitment"], ["ro_RO"], overwrite=overwrite)
            self.env.invalidate_all()
            self.assertEqual(self._brand_model_name(), "Marcă vehicul")

    def test_variant_modules(self):
        modules = self.Module._vehicle_ro_term_modules()
        self.assertIn("deltatech_vehicle_fitment", modules)
        self.assertNotIn("sale", modules)
