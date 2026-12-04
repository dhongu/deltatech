# ©  2023Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from unittest.mock import patch

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestProductCode(TransactionCase):
    def setUp(self):
        super().setUp()
        # admin/root are in the duplicate-codes bypass group of deltatech_product_unique_code
        # (when installed): the uniqueness checks must run as a user outside it
        user = self.env["res.users"].create(
            {
                "name": "Product Code Tester",
                "login": "product_code_tester",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )
        self.env = self.env(user=user, su=True)

        self.partner_a = self.env["res.partner"].create({"name": "Test"})

        # pregatire categorie noua pentru test in care se sa fie definita secventa de coduri

        # creare secventa de coduri
        sequence = self.env["ir.sequence"].create(
            {
                "name": "Product Code",
                "code": "product.code",
                "prefix": "TEST/",
                "padding": 4,
                "number_increment": 1,
                "implementation": "standard",
            }
        )
        # creare categorie noua
        self.product_category = self.env["product.category"].create(
            {
                "name": "Test",
                "sequence_id": sequence.id,
                "generate_barcode": True,
            }
        )

    def _skip_if_unique_code_installed(self):
        # deltatech_product_unique_code also rejects the codes of archived products
        if self.env.ref("deltatech_product_unique_code.group_product_duplicate_code", raise_if_not_found=False):
            self.skipTest("deltatech_product_unique_code rejects the codes of archived products")

    def test_new_product_template(self):
        # creare produs nou
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        # verificare daca a fost generat codul
        self.assertEqual(product_template.default_code, "TEST/0001")

    def test_new_product_product(self):
        # creare produs nou
        product_product = self.env["product.product"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        # verificare daca a fost generat codul
        self.assertEqual(product_product.default_code, "TEST/0001")

    def test_new_product_product_empty_string_code(self):
        # un sir gol (import, API) e tratat ca lipsa codului: codul vine din secventa,
        # iar barcode-ul din cod, nu aleatoriu
        self.product_category.write({"barcode_random": False})
        product_product = self.env["product.product"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
                "default_code": "",
                "barcode": "",
            }
        )
        self.assertEqual(product_product.default_code, "TEST/0001")
        self.assertEqual(product_product.barcode, "2000000000015")

    def test_now_product_with_barcode(self):
        self.product_category.write({"generate_barcode": True, "barcode_random": False})
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        self.assertTrue(product_template.barcode)
        self.assertTrue(product_template.barcode.startswith(self.product_category.prefix_barcode))

    def test_button_new_code(self):
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
                "default_code": "MANUAL001",
            }
        )
        self.assertEqual(product_template.default_code, "MANUAL001")
        product_template.button_new_code()
        # button_new_code only updates if code is in [False, "/", "auto"]
        self.assertEqual(product_template.default_code, "MANUAL001")

        product_template.default_code = "/"
        product_template.button_new_code()
        self.assertTrue(product_template.default_code.startswith("TEST/"))

        # Test button_new_code on product.product
        product_product = self.env["product.product"].create(
            {
                "name": "Test Product",
                "categ_id": self.product_category.id,
                "default_code": "PMANUAL001",
            }
        )
        self.assertEqual(product_product.default_code, "PMANUAL001")
        product_product.button_new_code()
        self.assertEqual(product_product.default_code, "PMANUAL001")

        product_product.default_code = "/"
        product_product.button_new_code()
        self.assertTrue(product_product.default_code.startswith("TEST/"))

    def test_button_new_code_variants(self):
        # Verify product.template.button_new_code updates variant codes
        attribute = self.env["product.attribute"].create({"name": "Color", "create_variant": "always"})
        val1 = self.env["product.attribute.value"].create({"name": "Red", "attribute_id": attribute.id})

        product_template = self.env["product.template"].create(
            {
                "name": "Template with Variant",
                "categ_id": self.product_category.id,
                "default_code": "TMANUAL",
                "attribute_line_ids": [(0, 0, {"attribute_id": attribute.id, "value_ids": [(6, 0, [val1.id])]})],
            }
        )
        variant = product_template.product_variant_ids[0]
        # Initially they might have codes or not depending on creation logic
        # Let's force them to "/"
        product_template.default_code = "/"
        variant.default_code = "/"

        product_template.button_new_code()

        self.assertTrue(product_template.default_code.startswith("TEST/"))
        self.assertEqual(variant.default_code, product_template.default_code)

    def test_force_new_code(self):
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
                "default_code": "MANUAL001",
            }
        )
        product_template.force_new_code()
        self.assertTrue(product_template.default_code.startswith("TEST/"))

    def test_product_variant_code(self):
        # Test variant creation and code generation
        attribute = self.env["product.attribute"].create({"name": "Size", "create_variant": "always"})
        val1 = self.env["product.attribute.value"].create({"name": "S", "attribute_id": attribute.id})
        val2 = self.env["product.attribute.value"].create({"name": "M", "attribute_id": attribute.id})

        product_template = self.env["product.template"].create(
            {
                "name": "Configurable Product",
                "categ_id": self.product_category.id,
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": attribute.id, "value_ids": [(6, 0, [val1.id, val2.id])]})
                ],
            }
        )
        # In this case, template should NOT get a code if it has variants (commented out in code but good to check current behavior)
        # Based on product.py lines 60-91 (commented out) and 118-149
        for variant in product_template.product_variant_ids:
            self.assertTrue(variant.default_code.startswith("TEST/"))

    def test_barcode_random(self):
        self.product_category.write({"generate_barcode": True, "barcode_random": True})
        product_template = self.env["product.template"].create(
            {
                "name": "Test Random Barcode",
                "categ_id": self.product_category.id,
            }
        )
        self.assertTrue(product_template.barcode)
        self.assertEqual(len(product_template.barcode), 13)  # EAN13

    def test_new_code_skips_used_codes(self):
        # coduri create pe alta cale decat secventa (import, scriere manuala)
        for code in ("TEST/0001", "TEST/0002", "TEST/0007"):
            self.env["product.product"].create({"name": code, "default_code": code})
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        # secventa propunea TEST/0001, deja folosit: se sare doar peste codurile ocupate
        self.assertEqual(product_template.default_code, "TEST/0003")
        self.assertEqual(self.product_category.sequence_id.number_next_actual, 4)

    def test_new_code_keeps_sequence_when_free(self):
        self.env["product.product"].create({"name": "Manual", "default_code": "TEST/0050"})
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        # codul dat de secventa e liber, deci nu se sare peste goluri
        self.assertEqual(product_template.default_code, "TEST/0001")

    def test_new_code_ignores_isolated_high_code(self):
        # cod izolat, mult peste contor (arhivat, ca CP3000023 la Ridacon): nu muta secventa
        self.env["product.product"].create({"name": "Old", "default_code": "TEST/9000", "active": False})
        self.env["product.product"].create({"name": "Used", "default_code": "TEST/0001"})
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        self.assertEqual(product_template.default_code, "TEST/0002")
        self.assertEqual(self.product_category.sequence_id.number_next_actual, 3)

    def test_new_code_long_block_uses_window(self):
        # bloc mai lung decat limita: rezerva muta secventa doar in fereastra, nu dupa codul izolat
        for number in (1, 2, 3, 4, 5, 9000):
            code = f"TEST/{number:04d}"
            self.env["product.product"].create({"name": code, "default_code": code})
        module = "odoo.addons.deltatech_product_code.models.product"
        with patch(module + ".CODE_SKIP_LIMIT", 3), patch(module + ".CODE_SYNC_WINDOW", 100):
            product_template = self.env["product.template"].create(
                {
                    "name": "Test",
                    "categ_id": self.product_category.id,
                }
            )
        self.assertEqual(product_template.default_code, "TEST/0006")

    def test_new_code_no_free_code_raises(self):
        for number in (1, 2, 3, 4):
            code = f"TEST/{number:04d}"
            self.env["product.product"].create({"name": code, "default_code": code})
        module = "odoo.addons.deltatech_product_code.models.product"
        with (
            patch(module + ".CODE_SKIP_LIMIT", 2),
            patch.object(type(self.env["product.template"]), "_sync_code_sequence", lambda *args: None),
            self.assertRaises(UserError),
        ):
            self.env["product.template"].create({"name": "Test", "categ_id": self.product_category.id})

    def test_new_code_skips_archived_code(self):
        self.env["product.product"].create({"name": "Old", "default_code": "TEST/0001", "active": False})
        product_template = self.env["product.template"].create(
            {
                "name": "Test",
                "categ_id": self.product_category.id,
            }
        )
        self.assertEqual(product_template.default_code, "TEST/0002")

    def test_duplicate_code_blocked_template(self):
        # produsele de test au company_id = False (NULL) -- cazul pe care
        # vechea constrangere SQL unique(default_code, active, company_id) il rata
        self.env["product.template"].create(
            {"name": "Prod A", "categ_id": self.product_category.id, "default_code": "DUP001"}
        )
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                {"name": "Prod B", "categ_id": self.product_category.id, "default_code": "DUP001"}
            )

    def test_duplicate_code_blocked_product(self):
        self.env["product.product"].create(
            {"name": "Var A", "categ_id": self.product_category.id, "default_code": "DUP002"}
        )
        with self.assertRaises(ValidationError):
            self.env["product.product"].create(
                {"name": "Var B", "categ_id": self.product_category.id, "default_code": "DUP002"}
            )

    def test_duplicate_code_blocked_shared_and_company(self):
        # un produs partajat (fara companie) si unul al companiei nu pot avea acelasi cod
        self.env["product.template"].create(
            {"name": "Prod A", "categ_id": self.product_category.id, "default_code": "DUP004"}
        )
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                {
                    "name": "Prod B",
                    "categ_id": self.product_category.id,
                    "default_code": "DUP004",
                    "company_id": self.env.company.id,
                }
            )

    def test_duplicate_code_blocked_in_same_batch(self):
        # doua coduri identice in acelasi create in lot trebuie blocate
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                [
                    {"name": "Prod A", "categ_id": self.product_category.id, "default_code": "DUP010"},
                    {"name": "Prod B", "categ_id": self.product_category.id, "default_code": "DUP010"},
                ]
            )

    def test_duplicate_code_archived_allowed(self):
        self._skip_if_unique_code_installed()
        # un produs arhivat nu trebuie sa blocheze refolosirea codului
        product_a = self.env["product.template"].create(
            {"name": "Prod A", "categ_id": self.product_category.id, "default_code": "DUP003"}
        )
        product_a.active = False
        product_b = self.env["product.template"].create(
            {"name": "Prod B", "categ_id": self.product_category.id, "default_code": "DUP003"}
        )
        self.assertEqual(product_b.default_code, "DUP003")

    def test_duplicate_code_archived_allowed_without_active_test(self):
        self._skip_if_unique_code_installed()
        # la importurile din marketplace contextul vine cu active_test=False
        product_a = self.env["product.template"].create(
            {"name": "Prod A", "categ_id": self.product_category.id, "default_code": "DUP005"}
        )
        product_a.active = False
        product_b = (
            self.env["product.template"]
            .with_context(active_test=False)
            .create({"name": "Prod B", "categ_id": self.product_category.id, "default_code": "DUP005"})
        )
        self.assertEqual(product_b.default_code, "DUP005")

    def test_show_not_unique(self):
        tmpl1 = self.env["product.template"].create({"name": "Dup 1", "default_code": "DUP/1"})
        tmpl2 = self.env["product.template"].create({"name": "Dup 2", "default_code": "UNIQ/1"})
        # constrangerea de unicitate blocheaza duplicatele; ele se creeaza direct in SQL
        self.env.flush_all()
        self.env.cr.execute("UPDATE product_template SET default_code = 'DUP/1' WHERE id = %s", (tmpl2.id,))
        self.env.cr.execute("UPDATE product_product SET default_code = 'DUP/1' WHERE product_tmpl_id = %s", (tmpl2.id,))
        self.env.invalidate_all()

        action = self.env["product.template"].show_not_unique()
        self.assertEqual(action["res_model"], "product.template")
        found = self.env["product.template"].search(action["domain"])
        self.assertIn(tmpl1, found)
        self.assertIn(tmpl2, found)

        action = self.env["product.product"].show_not_unique()
        self.assertEqual(action["res_model"], "product.product")
        found = self.env["product.product"].search(action["domain"])
        self.assertIn(tmpl1.product_variant_id, found)
        self.assertIn(tmpl2.product_variant_id, found)

    def test_gs1_barcode(self):
        self.product_category.write({"barcode_source": "gs1", "gs1_company_prefix": "5940000123"})
        self.assertEqual(self.product_category.gs1_available_count, 100)
        product_1 = self.env["product.product"].create({"name": "GS1 1", "categ_id": self.product_category.id})
        product_2 = self.env["product.product"].create({"name": "GS1 2", "categ_id": self.product_category.id})
        self.assertEqual(product_1.barcode, "5940000123000")
        self.assertEqual(product_2.barcode, "5940000123017")
        self.product_category.invalidate_recordset(["gs1_available_count"])
        self.assertEqual(self.product_category.gs1_available_count, 98)

    def test_gs1_barcode_batch_create(self):
        self.product_category.write({"barcode_source": "gs1", "gs1_company_prefix": "5940000123"})
        products = self.env["product.product"].create(
            [
                {"name": "GS1 batch 1", "categ_id": self.product_category.id},
                {"name": "GS1 batch 2", "categ_id": self.product_category.id},
                {"name": "GS1 batch 3", "categ_id": self.product_category.id},
            ]
        )
        self.assertEqual(products.mapped("barcode"), ["5940000123000", "5940000123017", "5940000123024"])

    def test_gs1_barcode_skips_used_codes(self):
        self.product_category.write({"barcode_source": "gs1", "gs1_company_prefix": "5940000123"})
        # cod alocat manual (sau importat) si arhivat: se continua peste el
        self.env["product.product"].create({"name": "Old", "barcode": "5940000123406", "active": False})
        product = self.env["product.product"].create({"name": "GS1", "categ_id": self.product_category.id})
        self.assertEqual(product.barcode, "5940000123413")

    def test_gs1_barcode_range_full(self):
        self.product_category.write({"barcode_source": "gs1", "gs1_company_prefix": "5940000123"})
        self.env["product.product"].create({"name": "Last", "barcode": "5940000123994"})
        self.product_category.invalidate_recordset(["gs1_available_count"])
        self.assertEqual(self.product_category.gs1_available_count, 0)
        with self.assertRaises(UserError):
            self.env["product.product"].create({"name": "GS1", "categ_id": self.product_category.id})

    def test_gs1_prefix_check(self):
        with self.assertRaises(ValidationError):
            self.product_category.write({"barcode_source": "gs1", "gs1_company_prefix": "59A123"})
        with self.assertRaises(ValidationError):
            self.product_category.write({"barcode_source": "gs1", "gs1_company_prefix": "594000012345"})
