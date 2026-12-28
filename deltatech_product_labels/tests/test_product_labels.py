# © 2025 Deltatech
# See README.rst file on addons root folder for license details

import base64
import re
from unittest.mock import patch

import requests

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestProductLabels(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Basic pricelist for price computation
        cls.pricelist = cls.env["product.pricelist"].create({"name": "PL Test"})
        # Base product/template for simple tests
        cls.product_tmpl = cls.env["product.template"].create(
            {
                "name": "Test Product Template",
                "list_price": 12.0,
            }
        )
        cls.product = cls.product_tmpl.product_variant_id
        # Ensure a default_code so barcode fallback works
        cls.product.default_code = "TP-001"
        # Storable, tracked product for stock/lot/quant tests
        cls.stock_tmpl = cls.env["product.template"].create(
            {
                "name": "Stocked Lot Product",
                "list_price": 5.0,
                "tracking": "lot",
                "is_storable": True,
            }
        )
        cls.stock_product = cls.stock_tmpl.product_variant_id
        cls.stock_product.default_code = "SLP-001"
        # Common locations/picking types
        cls.loc_stock = cls.env.ref("stock.stock_location_stock")
        cls.loc_cust = cls.env.ref("stock.stock_location_customers")
        cls.picking_type_in = cls.env.ref("stock.picking_type_in")
        cls.picking_type_out = cls.env.ref("stock.picking_type_out")

    def test_get_wrapped_and_action_override(self):
        # Enable override via system parameter
        ICP = self.env["ir.config_parameter"].sudo()
        ICP.set_bool("terrabit_labels.override_print_button", True)

        # get_wrapped should wrap by given length and hide default_code in display_name context
        wrapped = self.product.get_wrapped(5)
        self.assertIsInstance(wrapped, list)
        self.assertGreaterEqual(len(wrapped), 1)

        # action_open_label_layout should return our custom action when override is True
        action = self.product.action_open_label_layout()
        self.assertIsInstance(action, dict)
        self.assertEqual(action.get("res_model"), "product.product.label")

        # Disable override and ensure standard action is still a dict (sanity)
        ICP.set_bool("terrabit_labels.override_print_button", False)
        action2 = self.product.action_open_label_layout()
        self.assertIsInstance(action2, dict)

    def test_wizard_default_get_from_product_and_template(self):
        # From product.product context
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[self.product.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        self.assertTrue(wiz.label_lines, "Wizard should prefill label lines from product")
        self.assertEqual(wiz.label_lines[0].product_id, self.product)

        # Price compute via onchange_pricelist
        wiz.pricelist_id = self.pricelist.id
        wiz.onchange_pricelist()
        self.assertGreaterEqual(wiz.label_lines[0].price, 0.0)

        # From product.template context
        wiz2 = (
            self.env["product.product.label"]
            .with_context(active_model="product.template", active_ids=[self.product_tmpl.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        self.assertTrue(wiz2.label_lines, "Wizard should prefill label lines from template")
        self.assertIn(wiz2.label_lines[0].product_id.id, self.product_tmpl.product_variant_ids.ids)

    def test_print_labels_no_error(self):
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[self.product.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        # Call print; ensure it returns an action dict
        action = wiz.print_labels()
        self.assertIsInstance(action, dict)

    def test_get_saleorder_lines_and_default_from_so(self):
        # Create sale order with two lines for same product to test aggregation
        so = self.env["sale.order"].create({"partner_id": self.env["res.partner"].create({"name": "SO Cust"}).id})
        self.env["sale.order.line"].create(
            {
                "order_id": so.id,
                "product_id": self.product.id,
                "product_uom_qty": 2,
                "name": self.product.display_name,
                "price_unit": 10.0,
            }
        )
        self.env["sale.order.line"].create(
            {
                "order_id": so.id,
                "product_id": self.product.id,
                "product_uom_qty": 3,
                "name": self.product.display_name,
                "price_unit": 10.0,
            }
        )
        # Call get_saleorder_lines directly
        wiz_model = self.env["product.product.label"]
        lines_dict = wiz_model.get_saleorder_lines([so.id])
        self.assertIn(self.product.id, lines_dict)
        self.assertEqual(lines_dict[self.product.id]["quantity"], 5)
        # Default_get via context should turn dict into label_lines commands
        wiz = wiz_model.with_context(active_model="sale.order", active_ids=[so.id]).create(
            {"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id}
        )
        self.assertTrue(wiz.label_lines)
        self.assertEqual(sum(wiz.label_lines.mapped("quantity")), 5)

    def _make_quant(self, product, location, qty, lot=None):
        Quant = self.env["stock.quant"].with_context(inventory_mode=True)
        if lot:
            return Quant.create(
                {
                    "product_id": product.id,
                    "location_id": location.id,
                    "quantity": qty,
                    "lot_id": lot.id,
                }
            )
        return Quant.create(
            {
                "product_id": product.id,
                "location_id": location.id,
                "quantity": qty,
            }
        )

    def test_get_lot_and_quant_lines(self):
        # Create lot and quant for stock_product
        lot = self.env["stock.lot"].create({"name": "LOT-001", "product_id": self.stock_product.id})
        quant = self._make_quant(self.stock_product, self.loc_stock, 7.0, lot=lot)
        # get_lot_lines
        wiz_model = self.env["product.product.label"]
        lot_lines = wiz_model.get_lot_lines([lot.id])
        self.assertEqual(lot_lines[0][2]["lot"], "LOT-001")
        self.assertGreaterEqual(lot_lines[0][2]["quantity"], 1)
        # get_quant_lines
        quant_lines = wiz_model.get_quant_lines([quant.id])
        self.assertEqual(quant_lines[0][2]["product_id"], self.stock_product.id)
        self.assertEqual(quant_lines[0][2]["lot"], "LOT-001")
        self.assertEqual(quant_lines[0][2]["quantity"], 7.0)

    def test_get_picking_lines_and_generate_lots(self):
        # Create incoming picking with one move line for lot-tracked product without lot_name
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking_type_in.id,
                "location_id": self.loc_stock.id,
                "location_dest_id": self.loc_stock.id,
            }
        )
        move = self.env["stock.move"].create(
            {
                "product_id": self.stock_product.id,
                "uom_id": self.stock_product.uom_id.id,
                "product_uom_qty": 1.0,
                "picking_id": picking.id,
                "location_id": self.loc_stock.id,
                "location_dest_id": self.loc_stock.id,
            }
        )
        self.env["stock.move.line"].create(
            {
                "move_id": move.id,
                "product_id": self.stock_product.id,
                "uom_id": self.stock_product.uom_id.id,
                "picking_id": picking.id,
                "location_id": self.loc_stock.id,
                "location_dest_id": self.loc_stock.id,
            }
        )
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="stock.picking", active_ids=[picking.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        # get_picking_lines via default should reflect move lines
        self.assertTrue(wiz.label_lines)
        # Now generate lots should assign lot_name and rebuild lines
        wiz.auto_generate_lots = False
        wiz.generate_lots()
        self.assertTrue(picking.move_line_ids[0].lot_name)
        self.assertTrue(wiz.label_lines)

    def test_onchange_lots_option_product_and_template(self):
        # Prepare quants with lots for both product and template contexts
        lot = self.env["stock.lot"].create({"name": "L-ONCH", "product_id": self.stock_product.id})
        self._make_quant(self.stock_product, self.loc_stock, 4.0, lot=lot)
        # Template context
        wiz_t = (
            self.env["product.product.label"]
            .with_context(active_model="product.template", active_ids=[self.stock_tmpl.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        wiz_t.print_only_lots = True
        wiz_t.onchange_lots_option()
        self.assertTrue(wiz_t.label_lines)
        self.assertTrue(all(bool(l.lot) for l in wiz_t.label_lines))
        # Product context
        wiz_p = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[self.stock_product.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        wiz_p.print_only_lots = True
        wiz_p.onchange_lots_option()
        self.assertTrue(wiz_p.label_lines)
        # quantity is forced to 1 for product context according to implementation
        self.assertTrue(all(l.quantity == 1 for l in wiz_p.label_lines))

    def test_lots_only_selected_warehouse_with_stock(self):
        """Only the lots with positive stock in the selected warehouse are proposed (#4113)"""
        Quant = self.env["stock.quant"]
        wh_a = self.env["stock.warehouse"].create({"name": "WH Labels A", "code": "WLA"})
        wh_b = self.env["stock.warehouse"].create({"name": "WH Labels B", "code": "WLB"})
        lot_local, lot_other, lot_depleted = (
            self.env["stock.lot"].create({"name": name, "product_id": self.stock_product.id})
            for name in ("LBL-LOCAL", "LBL-OTHER", "LBL-DEPLETED")
        )
        # the same lot in two locations of warehouse A gives a single lot, with the total quantity
        shelf_a = self.env["stock.location"].create({"name": "Shelf", "location_id": wh_a.lot_stock_id.id})
        Quant._update_available_quantity(self.stock_product, wh_a.lot_stock_id, 2.0, lot_id=lot_local)
        Quant._update_available_quantity(self.stock_product, shelf_a, 1.0, lot_id=lot_local)
        Quant._update_available_quantity(self.stock_product, wh_b.lot_stock_id, 3.0, lot_id=lot_other)
        # received and taken out: the zero quant stays until the quant cleanup
        Quant._update_available_quantity(self.stock_product, wh_a.lot_stock_id, 1.0, lot_id=lot_depleted)
        Quant._update_available_quantity(self.stock_product, wh_a.lot_stock_id, -1.0, lot_id=lot_depleted)
        self.assertTrue(Quant.search([("lot_id", "=", lot_depleted.id), ("quantity", "=", 0)]))

        layout = self.env.ref("deltatech_product_labels.report_product_product_label")
        for model, record in (("product.product", self.stock_product), ("product.template", self.stock_tmpl)):
            wiz = (
                self.env["product.product.label"]
                .with_context(active_model=model, active_ids=record.ids, warehouse=wh_a.id)
                .create({"layout_id": layout.id})
            )
            self.assertEqual(wiz.warehouse_id, wh_a)
            wiz.print_only_lots = True
            wiz.onchange_lots_option()
            self.assertEqual(wiz.label_lines.mapped("lot"), ["LBL-LOCAL"], model)
            expected_qty = 1 if model == "product.product" else 3
            self.assertEqual(wiz.label_lines.quantity, expected_qty, model)
            self.assertEqual(len(wiz._get_print_lines()), expected_qty, model)

    def test_label_line_helpers(self):
        # Create wizard and a line
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[self.product.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        line = wiz.label_lines[0]
        # get_label_data
        data = line.get_label_data()
        self.assertEqual(data["label_id"], wiz.id)
        self.assertEqual(data["name"], line.product_id.name)
        # get_location_line should safely return False if feature not installed
        self.assertFalse(line.get_location_line())
        # get_barcode_url requires base url param
        self.env["ir.config_parameter"].sudo().set_str("web.base.url", "http://example.test")
        url = line.get_barcode_url(code_format="Code128", barcode="TEST", width=100, height=40)
        self.assertIsInstance(url, str)
        self.assertIn("/report/barcode/", url)
        # compute barcode image works with default_code fallback
        line._compute_barcode_image()
        self.assertTrue(line.barcode_image.startswith("data:image/svg+xml;base64,"))
        svg = base64.b64decode(line.barcode_image.split(",", 1)[1])
        self.assertIn(b"<svg", svg)

    def _render_labels(self, product, report_xmlid):
        report = self.env.ref(report_xmlid)
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[product.id])
            .create({"layout_id": report.id})
        )
        html, _ = report._render_qweb_html(report.report_name, wiz.ids)
        return wiz, html.decode() if isinstance(html, bytes) else html

    def test_barcode_image_is_single_svg_data_uri(self):
        # LABEL-001: the report must embed one valid SVG data URI, not a nested one
        ean_product = self.env["product.product"].create({"name": "EAN Product", "barcode": "5901234123457"})
        for product in (self.product, ean_product):
            for report_xmlid in (
                "deltatech_product_labels.report_product_product_label",
                "deltatech_product_labels.report_product_product_label_100x50",
                "deltatech_product_labels.report_product_product_label_a4_3x8",
                "deltatech_product_labels.report_product_product_label_40x25",
            ):
                wiz, html = self._render_labels(product, report_xmlid)
                line = wiz.label_lines[0]
                value = line.barcode_image
                prefix = "data:image/svg+xml;base64,"
                self.assertTrue(value.startswith(prefix), "barcode_image must be one SVG data URI")
                self.assertNotIn("data:", value[len(prefix) :], "barcode_image must not nest data URIs")
                self.assertTrue(base64.b64decode(value[len(prefix) :]).lstrip().startswith(b"<"))
                self.assertIn(value, html)
                self.assertNotIn("data:image/png;base64,", html)

    def test_barcode_image_product_without_code(self):
        # LABEL-001: a product without barcode/internal reference has no image and still renders
        product = self.env["product.product"].create({"name": "No Code Product"})
        wiz, html = self._render_labels(product, "deltatech_product_labels.report_product_product_label")
        self.assertFalse(wiz.label_lines[0].barcode_image)
        self.assertIn("No Code Product", html)

    def test_barcode_image_keeps_non_ean13_code(self):
        # LABEL-003: EAN-13 recomputes the check digit, so only a valid EAN-13 is drawn as EAN-13;
        # any other barcode must come out unchanged, in Code128, without an error
        def printed_text(barcode):
            product = self.env["product.product"].create({"name": f"Product {barcode}", "barcode": barcode})
            wiz, _html = self._render_labels(product, "deltatech_product_labels.report_product_product_label")
            svg = base64.b64decode(wiz.label_lines[0].barcode_image.split(",", 1)[1]).decode()
            return re.findall(r">([^<>]+)</text>", svg)

        # wrong check digit (the valid EAN-13 is 5555500000371), another length, letters
        for barcode in ("5555500000372", "1234567", "ABC-123/X"):
            self.assertEqual(printed_text(barcode), [barcode])
        # a valid EAN-13 keeps the EAN-13 symbology, which prints the digits in groups
        self.assertEqual(printed_text("5901234123457"), ["5", "901234", "123457"])

    def test_generate_lots_label_lines_use_lot_name(self):
        # LABEL-002: generated lot names (no lot_id yet) must reach the label lines
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking_type_in.id,
                "location_id": self.env.ref("stock.stock_location_suppliers").id,
                "location_dest_id": self.loc_stock.id,
            }
        )
        move = self.env["stock.move"].create(
            {
                "product_id": self.stock_product.id,
                "uom_id": self.stock_product.uom_id.id,
                "product_uom_qty": 2.0,
                "picking_id": picking.id,
                "location_id": picking.location_id.id,
                "location_dest_id": self.loc_stock.id,
            }
        )
        existing_lot = self.env["stock.lot"].create({"name": "LOT-EXIST", "product_id": self.stock_product.id})
        for lot in (False, existing_lot):
            self.env["stock.move.line"].create(
                {
                    "move_id": move.id,
                    "product_id": self.stock_product.id,
                    "uom_id": self.stock_product.uom_id.id,
                    "picking_id": picking.id,
                    "location_id": picking.location_id.id,
                    "location_dest_id": self.loc_stock.id,
                    "quantity": 1.0,
                    "lot_id": lot and lot.id,
                }
            )
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="stock.picking", active_ids=[picking.id])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        wiz.generate_lots()
        new_ml = picking.move_line_ids.filtered(lambda ml: not ml.lot_id)
        self.assertTrue(new_ml.lot_name)
        self.assertEqual(
            sorted(wiz.label_lines.mapped("lot")),
            sorted([new_ml.lot_name, "LOT-EXIST"]),
        )
        self.assertEqual(
            sorted(line.get_label_data()["lot"] for line in wiz.label_lines),
            sorted([new_ml.lot_name, "LOT-EXIST"]),
        )

    def test_default_layout_is_a4_then_last_printed(self):
        # the first wizard proposes the A4 sheet, the next ones the layout printed last by the user
        a4 = self.env.ref("deltatech_product_labels.report_product_product_label_a4_3x8")
        thermal = self.env.ref("deltatech_product_labels.report_product_product_label_40x25")
        wiz_model = self.env["product.product.label"].with_context(
            active_model="product.product", active_ids=[self.product.id]
        )
        wiz = wiz_model.create({})
        self.assertEqual(wiz.layout_id, a4)
        wiz.layout_id = thermal
        wiz.print_labels()
        self.assertEqual(wiz_model.create({}).layout_id, thermal)
        # the choice is per user
        other_user = self.env["res.users"].create(
            {"name": "Label User", "login": "label_user", "group_ids": [(4, self.env.ref("base.group_user").id)]}
        )
        self.assertEqual(wiz_model.with_user(other_user).create({}).layout_id, a4)

    def test_fixed_layouts_repeat_lines_by_quantity(self):
        # a label for each unit of quantity, a page break after each sheet of 24 labels
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[self.product.id])
            .create({})
        )
        wiz.label_lines.quantity = 25
        self.assertEqual(len(wiz._get_print_lines()), 25)
        report = self.env.ref("deltatech_product_labels.report_product_product_label_a4_3x8")
        html, _ = report._render_qweb_html(report.report_name, wiz.ids)
        html = html.decode()
        self.assertEqual(html.count('class="dt_label"'), 25)
        self.assertEqual(html.count('class="dt_page_break"'), 1)
        self.assertEqual(report.paperformat_id.format, "A4")
        report = self.env.ref("deltatech_product_labels.report_product_product_label_40x25")
        html, _ = report._render_qweb_html(report.report_name, wiz.ids)
        self.assertEqual(html.decode().count('class="dt_page_break"'), 24)
        self.assertEqual((report.paperformat_id.page_width, report.paperformat_id.page_height), (40, 25))

    def _create_zpl_layout(self, name, **vals):
        view = self.env["ir.ui.view"].create(
            {
                "name": "test_zpl_label",
                "type": "qweb",
                "key": "deltatech_product_labels.test_zpl_label",
                "arch": """<t t-name="deltatech_product_labels.test_zpl_label">
                    <t t-foreach="docs._get_print_lines()" t-as="line">^XA^FO20,20^FD<t t-out="line.product_id.name"/>^FS^XZ</t>
                </t>""",
            }
        )
        return self.env["ir.actions.report"].create(
            dict(
                name=name,
                model="product.product.label",
                report_type="qweb-text",
                report_name=view.key,
                **vals,
            )
        )

    def test_zpl_label_size(self):
        self.assertEqual(self._create_zpl_layout("Labels 40x30 ZPL")._get_zpl_label_size(), (40, 30, "8"))
        self.assertEqual(self._create_zpl_layout("Labels 58 x 43 ZPL (300 DPI)")._get_zpl_label_size(), (58, 43, "12"))
        self.assertEqual(self._create_zpl_layout("Labels ZPL")._get_zpl_label_size(), (101.6, 152.4, "8"))
        layout = self._create_zpl_layout("Labels 40x30", zpl_label_width=70, zpl_label_height=30, zpl_dpmm="12")
        self.assertEqual(layout._get_zpl_label_size(), (70, 30, "12"))

    def test_preview_zpl(self):
        layout = self._create_zpl_layout("Labels 40x30 ZPL")
        wiz = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=[self.product.id])
            .create({"layout_id": layout.id})
        )
        self.assertEqual(wiz.layout_type, "qweb-text")
        response = requests.Response()
        response.status_code = 200
        response._content = b"%PDF-1.4 preview"
        with patch("requests.post", return_value=response) as post:
            action = wiz.action_preview_zpl()
        url = post.call_args.args[0]
        self.assertTrue(url.endswith("/8dpmm/labels/1.57x1.18/"), url)
        self.assertIn(b"Test Product Template", post.call_args.kwargs["files"]["file"])
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertIn(f"id={wiz.id}&field=preview_pdf", action["url"])
        self.assertEqual(wiz.preview_pdf.content, b"%PDF-1.4 preview")
        # an error of the service is shown to the user
        response.status_code = 400
        response._content = b"ERROR: invalid ZPL"
        with patch("requests.post", return_value=response), self.assertRaises(UserError):
            wiz.action_preview_zpl()
        # the PDF layouts are printed directly, without preview
        wiz.layout_id = self.env.ref("deltatech_product_labels.report_product_product_label_a4_3x8")
        with self.assertRaises(UserError):
            wiz.action_preview_zpl()

    def test_fixed_layouts_print_price_incl_taxes(self):
        # the default layouts show the price with VAT, its currency and unit of measure
        tax = self.env["account.tax"].create(
            {"name": "VAT 21% labels", "amount": 21, "amount_type": "percent", "type_tax_use": "sale"}
        )
        product = self.env["product.product"].create(
            {"name": "Priced Product", "default_code": "PP-1", "list_price": 100.0, "taxes_id": [(6, 0, tax.ids)]}
        )
        for xmlid in ("a4_3x8", "100x50", "40x25"):
            wiz, html = self._render_labels(product, f"deltatech_product_labels.report_product_product_label_{xmlid}")
            line = wiz.label_lines[0]
            self.assertAlmostEqual(line.price_incl, 121.0)
            self.assertEqual(line.currency_id, self.env.company.currency_id)
            self.assertIn("121.00", html)
            self.assertIn("PP-1", html)
            self.assertIn('class="dt_label_price"', html)
        # without a price, no price block is printed
        free = self.env["product.product"].create({"name": "Free Product", "list_price": 0.0, "taxes_id": False})
        _wiz, html = self._render_labels(free, "deltatech_product_labels.report_product_product_label_a4_3x8")
        self.assertNotIn('class="dt_label_price"', html)

    def _unit_price_product(self, content=500.0, content_uom="uom.product_uom_gram", ref_uom="uom.product_uom_kgm"):
        return self.env["product.product"].create(
            {
                "name": "Unit Price Product",
                "default_code": "UP-1",
                "list_price": 10.0,
                "taxes_id": False,
                "label_net_content": content,
                "label_net_content_uom_id": self.env.ref(content_uom).id,
                "label_unit_price_uom_id": self.env.ref(ref_uom).id,
            }
        )

    def test_unit_price_printed_on_all_layouts(self):
        # 10.00 for 500 g -> 20.00 / kg, printed next to the selling price
        product = self._unit_price_product()
        for xmlid in ("a4_3x8", "100x50", "40x25"):
            wiz, html = self._render_labels(product, f"deltatech_product_labels.report_product_product_label_{xmlid}")
            line = wiz.label_lines[0]
            self.assertAlmostEqual(line.unit_price_incl, 20.0)
            self.assertEqual(line.unit_price_uom_id, self.env.ref("uom.product_uom_kgm"))
            self.assertIn('class="dt_label_unit_price"', html)
            self.assertIn("20.00", html)

    def test_unit_price_not_printed_when_equal_or_unset(self):
        # content equal to the reference unit: the unit price is the selling price, not printed
        same = self._unit_price_product(content=1.0, content_uom="uom.product_uom_kgm")
        wiz, html = self._render_labels(same, "deltatech_product_labels.report_product_product_label_a4_3x8")
        self.assertFalse(wiz.label_lines[0].unit_price_incl)
        self.assertNotIn("dt_label_unit_price", html.replace(".dt_label_unit_price", ""))
        # no net content configured
        plain = self.env["product.product"].create({"name": "Plain", "list_price": 10.0, "taxes_id": False})
        wiz, html = self._render_labels(plain, "deltatech_product_labels.report_product_product_label_100x50")
        self.assertFalse(wiz.label_lines[0].unit_price_incl)
        self.assertNotIn('class="dt_label_unit_price"', html)

    def test_unit_price_includes_taxes(self):
        tax = self.env["account.tax"].create(
            {"name": "VAT 21% unit", "amount": 21, "amount_type": "percent", "type_tax_use": "sale"}
        )
        product = self._unit_price_product()
        product.product_tmpl_id.taxes_id = tax
        line = self.env["product.product.label.line"].new({"product_id": product.id})
        self.assertAlmostEqual(line.price_incl, 12.1)
        self.assertAlmostEqual(line.unit_price_incl, 24.2)

    def test_unit_price_constraints(self):
        gram, litre = self.env.ref("uom.product_uom_gram"), self.env.ref("uom.product_uom_litre")
        tmpl = self.env["product.template"].create({"name": "Constraint Product"})
        with self.assertRaises(ValidationError):  # reference unit without net content
            tmpl.label_unit_price_uom_id = self.env.ref("uom.product_uom_kgm")
        with self.assertRaises(ValidationError):  # weight content, volume reference
            tmpl.write(
                {"label_net_content": 5.0, "label_net_content_uom_id": gram.id, "label_unit_price_uom_id": litre.id}
            )
        with self.assertRaises(ValidationError):  # non positive content
            tmpl.write(
                {
                    "label_net_content": -1.0,
                    "label_net_content_uom_id": gram.id,
                    "label_unit_price_uom_id": self.env.ref("uom.product_uom_kgm").id,
                }
            )

    def test_deposit_hook_printed_apart(self):
        product = self.env["product.product"].create({"name": "Deposit Product", "list_price": 3.0, "taxes_id": False})
        Line = type(self.env["product.product.label.line"])
        for xmlid in ("a4_3x8", "100x50", "40x25"):
            report = f"deltatech_product_labels.report_product_product_label_{xmlid}"
            wiz, html = self._render_labels(product, report)
            self.assertEqual(wiz.label_lines[0].deposit, 0.0)
            self.assertNotIn('class="dt_label_deposit"', html)
            with patch.object(Line, "_get_label_deposit", return_value=0.5):
                wiz, html = self._render_labels(product, report)
            self.assertAlmostEqual(wiz.label_lines[0].deposit, 0.5)
            self.assertAlmostEqual(wiz.label_lines[0].price_incl, 3.0)  # the deposit is not in the price
            self.assertIn('class="dt_label_deposit"', html)
