# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from base64 import b64decode

from lxml import html

from odoo import Command
from odoo.tests import TransactionCase, tagged
from odoo.tools.binary import BinaryBytes


@tagged("post_install", "-at_install")
class TestDeliverySlipTotals(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.with_delivery = "carrier_id" in cls.env["stock.picking"]._fields
        cls.unit = cls.env.ref("uom.product_uom_unit")
        cls.dozen = cls.env.ref("uom.product_uom_dozen")
        cls.kg = cls.env.ref("uom.product_uom_kgm")
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.stock = cls.warehouse.lot_stock_id
        cls.table, cls.screw, cls.sand = cls.env["product.product"].create(
            [
                {"name": "Table", "is_storable": True, "weight": 10, "uom_id": cls.unit.id},
                {"name": "Screw", "is_storable": True, "weight": 0.5, "uom_id": cls.unit.id},
                {"name": "Sand", "is_storable": True, "weight": 1, "uom_id": cls.kg.id},
            ]
        )
        for product in (cls.table, cls.screw, cls.sand):
            cls.env["stock.quant"]._update_available_quantity(product, cls.stock, 100)
        cls.picking = cls._create_picking(
            [(cls.table, 2, cls.unit), (cls.screw, 1, cls.dozen), (cls.sand, 2.5, cls.kg)]
        )

    @classmethod
    def _create_picking(cls, lines):
        customer = cls.env.ref("stock.stock_location_customers")
        picking = cls.env["stock.picking"].create(
            {
                "picking_type_id": cls.warehouse.out_type_id.id,
                "location_id": cls.stock.id,
                "location_dest_id": customer.id,
                "partner_id": cls.env["res.partner"].create({"name": "Customer"}).id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_qty": qty,
                            "uom_id": uom.id,
                            "location_id": cls.stock.id,
                            "location_dest_id": customer.id,
                        }
                    )
                    for product, qty, uom in lines
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        return picking

    def _text(self, name, picking=None):
        """The text of a named block of the delivery slip, or False if it is not printed."""
        picking = picking or self.picking
        content, _type = self.env["ir.actions.report"]._render_qweb_html("stock.report_deliveryslip", picking.ids)
        blocks = html.fromstring(content).xpath(f"//*[@name='{name}']")
        return " ".join(blocks[0].text_content().split()) if blocks else False

    def _validate(self, picking=None):
        picking = picking or self.picking
        picking.move_ids.picked = True
        picking.with_context(skip_backorder=True).button_validate()
        self.assertEqual(picking.state, "done")

    def _check_totals(self):
        self.assertEqual(self._text("total_quantity"), "Total quantity: 2.00 Units, 1.00 Dozens, 2.50 kg")
        # 2 x 10 + 12 x 0.5 + 2.5 x 1; with stock_delivery the weight is already printed, at the top
        weight = False if self.with_delivery else f"Total weight: 28.50 {self.table.weight_uom_name}"
        self.assertEqual(self._text("total_weight"), weight)
        self.assertFalse(self._text("total_packages"))

    def test_before_and_after_the_validation(self):
        self._check_totals()
        self._validate()
        self._check_totals()

    def test_partial_delivery(self):
        """After the validation, only the delivered quantity counts."""
        picking = self._create_picking([(self.table, 5, self.unit), (self.screw, 3, self.unit)])
        picking.move_ids[0].quantity = 2
        picking.move_ids[1].quantity = 0
        self._validate(picking)
        self.assertEqual(self._text("total_quantity", picking), "Total quantity: 2.00 Units")
        if not self.with_delivery:
            self.assertIn("20.00", self._text("total_weight", picking))

    def test_nothing_reserved(self):
        picking = self._create_picking([(self.table, 5, self.unit)])
        picking.do_unreserve()
        self.assertFalse(self._text("delivery_slip_totals", picking))
        self.assertTrue(self._text("delivery_slip_signatures", picking))

    def test_no_weight(self):
        self.table.weight = 0
        picking = self._create_picking([(self.table, 1, self.unit)])
        self.assertFalse(self._text("total_weight", picking))

    def test_shipping_weight_not_repeated(self):
        if not self.with_delivery:
            self.skipTest("stock_delivery is not installed")
        self.picking.shipping_weight = 30
        self.assertFalse(self._text("total_weight"))
        self.assertTrue(self._text("total_quantity"))
        self.picking.shipping_weight = 0
        self.assertIn("28.50", self._text("total_weight"))

    def test_packages(self):
        packages = self.env["stock.package"].create([{"name": "BOX-1"}, {"name": "BOX-2"}])
        lines = self.picking.move_line_ids
        lines[0].result_package_id = packages[0]
        (lines - lines[0]).result_package_id = packages[1]
        self.assertEqual(self._text("total_packages"), "Number of packages: 2")
        self._validate()
        self.assertEqual(self._text("total_packages"), "Number of packages: 2")
        self.company.x_hide_slip_packages = True
        self.assertFalse(self._text("total_packages"))

    def test_signatures(self):
        text = self._text("delivery_slip_signatures")
        self.assertIn("Handed over by", text)
        self.assertIn("Received by", text)
        # 1x1 PNG
        png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNg+M/AAAADAQEAGN2N2wAAAABJRU5ErkJggg=="
        self.picking.signature = BinaryBytes(b64decode(png))
        self.assertFalse(self._text("delivery_slip_signatures"), "Signed in Odoo")

    def test_options(self):
        for option, block in (
            ("x_hide_slip_quantity", "total_quantity"),
            ("x_hide_slip_weight", "total_weight"),
            ("x_hide_slip_signatures", "delivery_slip_signatures"),
        ):
            with self.subTest(option=option):
                if not (block == "total_weight" and self.with_delivery):
                    self.assertTrue(self._text(block))
                self.company[option] = True
                self.assertFalse(self._text(block))
        self.assertFalse(self._text("delivery_slip_totals"))

    def test_setting(self):
        """The options of the settings are written on the company."""
        names = ["x_hide_slip_quantity", "x_hide_slip_weight", "x_hide_slip_packages", "x_hide_slip_signatures"]
        self.env["res.config.settings"].create(dict.fromkeys(names, True)).execute()
        for name in names:
            self.assertTrue(self.company[name], name)
