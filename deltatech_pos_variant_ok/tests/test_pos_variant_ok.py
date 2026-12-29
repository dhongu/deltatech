# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import tagged

from odoo.addons.deltatech_product_variant_ok.tests.test_product_variant_ok import VariantOkCommon


@tagged("post_install", "-at_install")
class TestPosVariantOk(VariantOkCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pos_template = cls._create_template("POS T-shirt", available_in_pos=True)
        cls.pos_small, cls.pos_medium, cls.pos_large = cls.pos_template.product_variant_ids

    def test_sync_with_template(self):
        self.assertFalse(any(self.template.product_variant_ids.mapped("variant_pos_ok")))
        self.assertTrue(all(self.pos_template.product_variant_ids.mapped("variant_pos_ok")))
        self.pos_template.product_variant_ids.variant_pos_ok = False
        self.assertFalse(self.pos_template.available_in_pos)
        self.pos_medium.variant_pos_ok = True
        self.assertTrue(self.pos_template.available_in_pos)
        self.assertFalse(self.pos_small.variant_pos_ok)

    def test_session_data(self):
        self.pos_small.variant_pos_ok = False
        self.pos_medium.variant_sale_ok = False
        config = self.env["pos.config"].create({"name": "Shop"})
        config.open_ui()
        data = self.env["product.template"].load_product_from_pos(config.id, [("id", "=", self.pos_template.id)])
        archived = {tuple(combination) for combination in data["product.template"][0]["_archived_combinations"]}
        self.assertEqual(
            archived,
            {tuple(p.product_template_attribute_value_ids.ids) for p in self.pos_small | self.pos_medium},
        )
        flags = {p["id"]: (p["variant_sale_ok"], p["variant_pos_ok"]) for p in data["product.product"]}
        self.assertEqual(flags[self.pos_small.id], (True, False))
        self.assertEqual(flags[self.pos_medium.id], (False, True))
        self.assertEqual(flags[self.pos_large.id], (True, True))
