# ©  2025 Terrabit
#              Voicu Stefan <stefan(@)terrabit(.)ro
# See README.rst file on addons root folder for license details

from psycopg2 import IntegrityError

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger

# 1x1 px PNG valid (imagine pentru image_1920)
IMG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGM4wcAAAAJcAMlDyBJGAAAAAElFTkSuQmCC"


@tagged("post_install", "-at_install")
class TestProductVisibility(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Product = cls.env["product.template"]
        cls.category = cls.env["product.public.category"].create({"name": "Test categ"})

    def _make_full_product(self):
        product = self.Product.create(
            {
                "name": "Produs complet",
                "default_code": "SKU-001",
                "list_price": 100.0,
                "image_1920": IMG,
                "website_description": "<p>Descriere amplă cu specificații.</p>",
                "description_ecommerce": "<p>Descriere scurtă.</p>",
                "website_meta_title": "Titlu SEO",
                "website_meta_description": "Descriere SEO",
                "website_meta_keywords": "cuvinte, cheie",
                "public_categ_ids": [(4, self.category.id)],
            }
        )
        self.env["product.image"].create(
            [
                {"name": "img1", "image_1920": IMG, "product_tmpl_id": product.id},
                {"name": "img2", "image_1920": IMG, "product_tmpl_id": product.id},
            ]
        )
        return product

    def test_empty_product_is_hidden(self):
        product = self.Product.create({"name": "Produs gol"})
        self.assertLess(product.website_visibility_score, 40)
        self.assertEqual(product.website_visibility_level, "hidden")

    def test_full_product_is_optimal(self):
        product = self._make_full_product()
        # galeria se calculează la crearea imaginilor -> forțăm reevaluarea
        product.invalidate_recordset()
        self.assertEqual(product.website_visibility_score, 100)
        self.assertEqual(product.website_visibility_level, "optimal")

    def test_partial_product_is_good(self):
        # SEO(25) + imagine(18) + descriere website(15) + categorie(12) + preț(5) = 75
        product = self.Product.create(
            {
                "name": "Produs parțial",
                "list_price": 50.0,
                "image_1920": IMG,
                "website_description": "<p>Descriere.</p>",
                "website_meta_title": "T",
                "website_meta_description": "D",
                "website_meta_keywords": "k",
                "public_categ_ids": [(4, self.category.id)],
            }
        )
        self.assertEqual(product.website_visibility_score, 75)
        self.assertEqual(product.website_visibility_level, "good")

    def test_recompute_action(self):
        criterion = self.env.ref("deltatech_product_visibility.criterion_seo")
        criterion.action_recompute_scores()

    def test_negative_weight_rejected(self):
        criterion = self.env.ref("deltatech_product_visibility.criterion_seo")
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.cr.savepoint():
            criterion.write({"weight": -90})
            criterion.flush_recordset()
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["deltatech.product.visibility.criterion"].create(
                {"name": "Negativ", "code": "default_code", "weight": -5}
            ).flush_recordset()

    def test_sku_on_variants(self):
        # pe un produs cu mai multe variante, referința internă e pe variante, nu pe șablon
        attribute = self.env["product.attribute"].create(
            {"name": "Culoare", "value_ids": [(0, 0, {"name": "Roșu"}), (0, 0, {"name": "Albastru"})]}
        )
        product = self.Product.create(
            {
                "name": "Produs cu variante",
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": attribute.id, "value_ids": [(6, 0, attribute.value_ids.ids)]})
                ],
            }
        )
        self.assertEqual(len(product.product_variant_ids), 2)
        self.assertFalse(product._get_visibility_checks()["default_code"])
        score_without_sku = product.website_visibility_score

        product.product_variant_ids[0].default_code = "VAR-RED"
        self.assertTrue(product._get_visibility_checks()["default_code"])
        self.assertEqual(product.website_visibility_score, score_without_sku + 5)

    def test_recompute_requires_admin(self):
        action = self.env.ref("deltatech_product_visibility.visibility_recompute_action")
        self.assertIn(self.env.ref("base.group_system"), action.group_ids)

        sale_manager = new_test_user(self.env, login="vis_sale_manager", groups="sales_team.group_sale_manager")
        criterion = self.env.ref("deltatech_product_visibility.criterion_seo").with_user(sale_manager)
        with self.assertRaises(AccessError):
            criterion.action_recompute_scores()

    def test_menu_without_sales_app(self):
        # meniul criteriilor stă în Website (dependența modulului), nu în aplicația Vânzări
        menu = self.env.ref("deltatech_product_visibility.menu_visibility_criterion")
        self.assertEqual(menu.parent_id, self.env.ref("website_sale.menu_catalog"))

    def test_badge_labels_in_english(self):
        product = self.Product.with_context(lang="en_US").create({"name": "Produs EN", "is_published": False})
        badge = str(product.website_visibility_badge)
        self.assertIn("Invisible", badge)
        self.assertIn("Unpublished", badge)

    def test_sku_ignores_archived_variants(self):
        # o variantă arhivată cu cod nu contează, indiferent de contextul active_test
        attribute = self.env["product.attribute"].create(
            {"name": "Mărime", "value_ids": [(0, 0, {"name": "S"}), (0, 0, {"name": "M"})]}
        )
        product = self.Product.create(
            {
                "name": "Produs cu variantă arhivată",
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": attribute.id, "value_ids": [(6, 0, attribute.value_ids.ids)]})
                ],
            }
        )
        archived = product.product_variant_ids[0]
        archived.write({"default_code": "ARH-S", "active": False})
        self.assertFalse(product._get_visibility_checks()["default_code"])
        self.assertFalse(product.with_context(active_test=False)._get_visibility_checks()["default_code"])

    def test_recompute_ignores_archived_criteria(self):
        # un criteriu dezactivat nu intră în scor nici la recalculare (context active_test=False)
        product = self.Product.create({"name": "Produs SKU", "default_code": "SKU-X"})
        self.env.ref("deltatech_product_visibility.criterion_seo").active = False
        product.invalidate_recordset()
        product._compute_website_visibility()
        normal_score = product.website_visibility_score

        self.env.ref("deltatech_product_visibility.criterion_seo").action_recompute_scores()
        self.assertEqual(product.website_visibility_score, normal_score)
        product.with_context(active_test=False)._compute_website_visibility()
        self.assertEqual(product.website_visibility_score, normal_score)
