import importlib.util

from odoo.tests import TransactionCase, tagged
from odoo.tools import SQL
from odoo.tools.misc import file_path


def load_script(path):
    spec = importlib.util.spec_from_file_location("pre_migrate", file_path(path))
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


@tagged("post_install", "-at_install")
class TestMigration(TransactionCase):
    def test_old_anchor_replaced(self):
        """The template of 19.0 and its copy on a website get the anchor of the product page of 20.0."""
        script = load_script("deltatech_alternative_website/migrations/20.0.1.0.14/pre-migrate.py")
        website = self.env["website"].search([], limit=1)
        view = self.env.ref("deltatech_alternative_website.product_used_for")
        view.with_context(website_id=website.id).write({"name": "Used For (website)"})
        views = self.env["ir.ui.view"].with_context(active_test=False).search([("key", "=", view.key)])
        self.assertEqual(len(views), 2)
        self.env.cr.execute(
            SQL(
                "UPDATE ir_ui_view SET arch_db = replace(arch_db::text, %s, %s)::jsonb WHERE id IN %s",
                script.NEW_ANCHOR,
                script.OLD_ANCHOR,
                tuple(views.ids),
            )
        )
        self.env.invalidate_all()
        for one in views:
            self.assertIn(script.OLD_ANCHOR, one.arch_db)

        script.migrate(self.env.cr, "19.0.1.0.15")
        self.env.invalidate_all()
        for one in views:
            self.assertIn(script.NEW_ANCHOR, one.arch_db)
            self.assertNotIn(script.OLD_ANCHOR, one.arch_db)
        product_page = self.env.ref("website_sale.product")
        product_page.with_context(website_id=website.id).get_combined_arch()
