# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.modules.migration import load_script
from odoo.tests import Form, TransactionCase, tagged

from odoo.addons.deltatech_sms_sale.hooks import post_init_hook


@tagged("post_install", "-at_install")
class TestSmsSaleMigration(TransactionCase):
    def _companies(self):
        """A company without templates, one with its own template and one with the options off."""
        template = self.env.ref("deltatech_sms_sale.sms_template_data_sale_order_confirm")
        own = template.copy({"name": "Own template"})
        missing, custom, off = self.env["res.company"].create([{"name": name} for name in ("Missing", "Custom", "Off")])
        no_template = {"sale_order_sms_post_template_id": False, "sale_order_sms_confirm_template_id": False}
        missing.write(no_template)
        custom.write({"sale_order_sms_post_template_id": own.id, "sale_order_sms_confirm_template_id": own.id})
        off.write({**no_template, "sale_order_sms_post": False, "sale_order_sms_confirm": False})
        return missing, custom, off, own

    def test_install_sets_the_missing_templates(self):
        missing, custom, off, own = self._companies()
        post_init_hook(self.env)
        for option in ("post", "confirm"):
            with self.subTest(option=option):
                field = f"sale_order_sms_{option}_template_id"
                default = self.env.ref(f"deltatech_sms_sale.sms_template_data_sale_order_{option}")
                self.assertEqual(missing[field], default)
                self.assertEqual(custom[field], own)
                self.assertFalse(off[field])
        with Form(self.env["res.config.settings"].with_company(missing)) as settings:
            self.assertTrue(settings.sale_order_sms_post)

    def test_migration_turns_off_the_options_without_template(self):
        missing, custom, off, own = self._companies()
        self.env.flush_all()
        script = load_script(
            "deltatech_sms_sale/migrations/20.0.1.0.6/post-migrate.py", "deltatech_sms_sale_post_20_0_1_0_6"
        )
        script.migrate(self.env.cr, "20.0.1.0.5")
        self.env.invalidate_all()
        for option in ("sale_order_sms_post", "sale_order_sms_confirm"):
            with self.subTest(option=option):
                self.assertFalse(missing[option])
                self.assertFalse(missing[f"{option}_template_id"])
                self.assertTrue(custom[option])
                self.assertEqual(custom[f"{option}_template_id"], own)
                self.assertFalse(off[option])
        with Form(self.env["res.config.settings"].with_company(missing)) as settings:
            self.assertFalse(settings.sale_order_sms_post)
