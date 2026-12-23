# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import AccessError
from odoo.modules.module import get_module_path
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools.misc import file_path
from odoo.tools.translate import TranslationImporter


@tagged("post_install", "-at_install")
class TestSaleSmsTemplates(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.confirm = cls.env.ref("deltatech_sms_sale.sms_template_data_sale_order_confirm")
        cls.post = cls.env.ref("deltatech_sms_sale.sms_template_data_sale_order_post")
        cls.order = cls.env["sale.order"].create({"partner_id": cls.env["res.partner"].create({"name": "SMS"}).id})

    def _render(self, template, lang):
        template = template.with_context(lang=lang)
        return template._render_field("body", self.order.ids)[self.order.id]

    def test_default_body(self):
        """No leading blank line, no non-GSM "n°", the order is rendered"""
        for template in self.confirm + self.post:
            text = self._render(template, "en_US")
            self.assertEqual(text, text.strip())
            self.assertNotIn("°", text)
            self.assertIn(self.order.name, text)
            self.assertIn(self.order.company_id.name, text)

    def test_romanian_body_is_rendered(self):
        self.env["res.lang"]._activate_lang("ro_RO")
        importer = TranslationImporter(self.env.cr, verbose=False)
        importer.load_file(file_path(f"{get_module_path('deltatech_sms_sale')}/i18n/ro.po"), "ro_RO")
        importer.save(overwrite=True)
        self.env.invalidate_all()
        for template in self.confirm + self.post:
            text = self._render(template, "ro_RO")
            self.assertTrue(text.startswith(self.order.company_id.name), text)
            self.assertIn("comanda nr. " + self.order.name, text)
            self.assertNotIn("$", text)
            self.assertNotIn("{", text)

    def _sale_manager(self, *extra_groups):
        groups = ",".join(("sales_team.group_sale_manager",) + extra_groups)
        return new_test_user(self.env, login="sms_sale_manager", groups=groups)

    def _partner_template(self):
        return self.env["sms.template"].create(
            {"name": "Partner SMS", "model_id": self.env.ref("base.model_res_partner").id, "body": "Hello"}
        )

    def test_sale_manager_reads_all_templates(self):
        other = self._partner_template().with_user(self._sale_manager())
        self.assertEqual(other.body, "Hello")

    def test_sale_manager_changes_only_sale_templates(self):
        # core: saving a template with such placeholders also needs the Mail Template Editor group
        user = self._sale_manager("mail.group_mail_template_editor")
        self.confirm.with_user(user).write({"name": "Changed"})
        other = self._partner_template().with_user(user)
        # sale_sms, when installed, also gives the sales managers the contact templates
        if "sale_sms" not in self.env["ir.module.module"]._installed():
            with self.assertRaises(AccessError):
                other.write({"name": "Changed"})
            with self.assertRaises(AccessError):
                other.unlink()
