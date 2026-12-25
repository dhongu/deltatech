from importlib.util import module_from_spec, spec_from_file_location

from odoo.tests import tagged
from odoo.tools import file_path

from odoo.addons.point_of_sale.tests.test_frontend import TestPointOfSaleHttpCommon


@tagged("post_install", "-at_install")
class TestPosExtraLine(TestPointOfSaleHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.deposit = cls.env["product.product"].create(
            {"name": "Bottle Deposit", "available_in_pos": True, "list_price": 0.5, "taxes_id": False}
        )
        cls.water = cls.env["product.template"].create(
            {
                "name": "Bottled Water",
                "available_in_pos": True,
                "list_price": 2.0,
                "taxes_id": False,
                "extra_product_id": cls.deposit.id,
                "extra_qty": 2.0,
            }
        )

        cls.juice = cls.env["product.template"].create(
            {
                "name": "Canned Juice",
                "available_in_pos": True,
                "list_price": 3.0,
                "taxes_id": False,
                "extra_product_id": cls.deposit.id,
            }
        )

    def test_extra_fields_loaded_in_pos(self):
        """The POS needs the extra product configuration on the template to add the extra line."""
        fields = self.env["product.template"]._load_pos_data_fields(self.main_pos_config.id)
        self.assertTrue({"extra_product_id", "extra_percent", "extra_qty"} <= set(fields))

    def test_extra_line_follows_main_line(self):
        self.start_pos_tour("DeltatechExtraLinePosTour")

    def test_main_line_stays_selected(self):
        """#4891: the quantity typed after adding a product is applied to it, not to the extra line."""
        self.juice.product_variant_id.barcode = "4891000000017"
        self.start_pos_tour("DeltatechExtraLinePosSelectionTour")

    def test_cancelled_main_line_adds_no_extra(self):
        """POSEXTRA-001: no extra line when the main product addition is cancelled."""
        chair = self.env["product.template"].search(
            [("name", "=", "Configurable Chair"), ("available_in_pos", "=", True)], limit=1
        )
        self.assertTrue(chair)
        chair.write({"extra_product_id": self.deposit.id, "extra_qty": 1.0})
        self.start_pos_tour("DeltatechExtraLinePosCancelTour")

    def test_return_preset_extra_line_is_negative(self):
        """POSEXTRA-003: the first extra line follows the quantity of the main line."""
        preset = self.env["pos.preset"].create({"name": "Return", "is_return": True})
        self.main_pos_config.write(
            {
                "use_presets": True,
                "default_preset_id": preset.id,
                "available_preset_ids": [(6, 0, preset.ids)],
            }
        )
        self.start_pos_tour("DeltatechExtraLinePosReturnTour")

    def test_manual_line_is_kept(self):
        """POSEXTRA-004: a line of the extra product added by the cashier is not overwritten."""
        self.start_pos_tour("DeltatechExtraLinePosManualTour")

    def test_refund_brings_extra_line(self):
        """The extra line is returned with its product, in partial and repeated returns."""
        self.start_pos_tour("DeltatechExtraLinePosRefundTour")

    def test_migration_flags_existing_extra_lines(self):
        """Receipts older than the flag: only the sold line of the extra product is flagged."""
        self.main_pos_config.with_user(self.pos_user).open_ui()
        water = self.water.product_variant_id

        def create_order(*lines):
            return self.env["pos.order"].create(
                {
                    "session_id": self.main_pos_config.current_session_id.id,
                    "amount_tax": 0,
                    "amount_total": 0,
                    "amount_paid": 0,
                    "amount_return": 0,
                    "lines": [
                        (0, 0, {"product_id": product.id, "qty": qty, "price_subtotal": 0, "price_subtotal_incl": 0})
                        for product, qty in lines
                    ],
                }
            )

        sold = create_order((water, 3), (self.deposit, 6), (self.deposit, -5))
        only_deposit = create_order((self.deposit, 2))
        self.env.flush_all()
        path = file_path("deltatech_sale_add_extra_line_pos/migrations/19.0.1.1.0/post-migration.py")
        spec = spec_from_file_location("post_migration", path)
        migration = module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, "19.0.1.0.6")
        self.env.invalidate_all()
        self.assertEqual(sold.lines.mapped("is_extra_line"), [False, True, False])
        self.assertFalse(only_deposit.lines.is_extra_line)
