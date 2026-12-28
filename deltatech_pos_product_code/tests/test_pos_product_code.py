# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestPosProductCode(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cashier = new_test_user(cls.env, "code_cashier", groups="base.group_user,point_of_sale.group_pos_user")
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Coded product",
                "available_in_pos": True,
                "seller_ids": [
                    Command.create({"partner_id": cls.vendor.id, "product_code": "VND-1", "min_qty": 1}),
                    Command.create({"partner_id": cls.vendor.id, "product_code": "VND-1", "min_qty": 10}),
                    Command.create({"partner_id": cls.vendor.id, "product_code": "VND-2", "min_qty": 20}),
                    Command.create({"partner_id": cls.vendor.id, "min_qty": 30}),
                ],
            }
        )
        cls.template = cls.product.product_tmpl_id
        cls.env["product.uom"].create(
            {"product_id": cls.product.id, "uom_id": cls.env.ref("uom.product_uom_dozen").id, "barcode": "BOX-777"}
        )

    def _load(self, field, word):
        """The answer to the search on the server, made by a cashier (see product_screen.esm.js)."""
        domain = [(field, "ilike", word), ("available_in_pos", "=", True), ("sale_ok", "=", True)]
        templates = self.env["product.template"].with_user(self.cashier)
        return templates.load_product_from_pos(self.main_pos_config.id, domain)

    def test_defaults(self):
        config = self.env["pos.config"].new({})
        self.assertEqual(config.product_card_code, "none")
        self.assertFalse(config.line_show_reference)

    def test_settings(self):
        self.env["res.config.settings"].create(
            {
                "pos_config_id": self.main_pos_config.id,
                "pos_product_card_code": "reference_barcode",
                "pos_line_show_reference": True,
            }
        ).execute()
        self.assertEqual(self.main_pos_config.product_card_code, "reference_barcode")
        self.assertTrue(self.main_pos_config.line_show_reference)

    def test_search_on_the_server(self):
        self.main_pos_config.with_user(self.pos_user).open_ui()
        for field, word in (
            ("product_variant_ids.product_uom_ids.barcode", "ox-77"),
            ("seller_ids.product_code", "nd-2"),
        ):
            with self.subTest(field=field):
                result = self._load(field, word)
                self.assertEqual([product["id"] for product in result["product.template"]], self.template.ids)
                codes = result["product.template"][0]["pos_supplier_codes"].split()
                self.assertCountEqual(codes, ["VND-1", "VND-2"])
                self.assertEqual([packaging["barcode"] for packaging in result["product.uom"]], ["BOX-777"])

    def test_vendor_code_of_another_company(self):
        company = self.env["res.company"].create({"name": "Other company"})
        self.template.seller_ids[0].copy({"product_code": "SECRET", "company_id": company.id})
        # As in a new request: the vendors read by the test are still in the cache
        self.env.invalidate_all()
        codes = self.template.with_user(self.cashier).pos_supplier_codes
        self.assertIn("VND-1", codes)
        self.assertNotIn("SECRET", codes)

    def test_not_in_self_order(self):
        """The self-order page is public: the codes of the vendors must not get there."""
        if "self_ordering_mode" not in self.env["pos.config"]._fields:
            self.skipTest("pos_self_order is not installed")
        fields = self.env["product.template"]._load_pos_self_data_fields(self.main_pos_config)
        self.assertNotIn("pos_supplier_codes", fields)
        self.assertIn("default_code", fields)
