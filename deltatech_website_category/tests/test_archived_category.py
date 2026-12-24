# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestArchivedCategory(TransactionCase):
    """Archiving a category must not blank its display name (#4535)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Category = cls.env["product.public.category"]
        cls.parent = Category.create({"name": "TB Archived Parent"})
        cls.child = Category.create({"name": "TB Child", "parent_id": cls.parent.id})

    def test_archived_category_keeps_display_name(self):
        self.parent.action_archive()
        self.env.invalidate_all()
        self.assertEqual(self.parent.display_name, "TB Archived Parent")

    def test_child_of_archived_category_keeps_path(self):
        self.parent.action_archive()
        self.env.invalidate_all()
        self.assertEqual(self.child.display_name, "TB Archived Parent / TB Child")
