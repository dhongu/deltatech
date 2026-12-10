# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
import json
import re
from unittest.mock import MagicMock, patch

from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

USABLE = b"""<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"><soapenv:Body>
<verify:VerifyDeclarationResponse xmlns:verify="http://ec.europa.eu/tracesnt/certificate/eudr/verification/v4">
<verify:result>EXISTING_USABLE</verify:result><verify:status>AVAILABLE</verify:status>
<verify:dateTime>2026-12-10T10:00:00.000Z</verify:dateTime></verify:VerifyDeclarationResponse>
</soapenv:Body></soapenv:Envelope>"""
NOT_FOUND = b"""<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"><soapenv:Body>
<verify:VerifyDeclarationResponse xmlns:verify="http://ec.europa.eu/tracesnt/certificate/eudr/verification/v4">
<verify:result>NON_EXISTENT</verify:result><verify:dateTime>2026-12-10T10:00:00.000Z</verify:dateTime>
</verify:VerifyDeclarationResponse></soapenv:Body></soapenv:Envelope>"""

POLYGON = {"type": "Polygon", "coordinates": [[[24.1, 45.6], [24.2, 45.6], [24.2, 45.7], [24.1, 45.6]]]}


@tagged("post_install", "-at_install")
class TestEudr(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.company = cls.env.company
        cls.env.user.sudo().group_ids = [
            Command.link(cls.env.ref("sales_team.group_sale_salesman").id),
            Command.link(cls.env.ref("stock.group_stock_manager").id),
        ]
        cls.company.eudr_missing_policy = "block"
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.stock = cls.warehouse.lot_stock_id
        cls.supplier_loc = cls.env.ref("stock.stock_location_suppliers")
        cls.customer_loc = cls.env.ref("stock.stock_location_customers")
        cls.production_loc = cls.env["stock.location"].search(
            [("usage", "=", "production"), ("company_id", "in", (cls.company.id, False))], limit=1
        )
        cls.hs_4407 = cls.env.ref("deltatech_eudr.hs_4407")
        cls.hs_940360 = cls.env.ref("deltatech_eudr.hs_940360")
        cls.lumber = cls.env["product.product"].create(
            {
                "name": "Oak lumber 50 mm",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "weight": 700.0,
                "volume": 0.35,
                "eudr_relevant": True,
                "eudr_hs_code_id": cls.hs_4407.id,
                "eudr_species_common": "Oak",
                "eudr_species_scientific": "Quercus robur",
            }
        )
        cls.table = cls.env["product.product"].create(
            {
                "name": "Oak table",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "eudr_relevant": True,
                "eudr_hs_code_id": cls.hs_940360.id,
                "list_price": 1000.0,
            }
        )
        cls.screw = cls.env["product.product"].create({"name": "Screw", "type": "consu", "is_storable": True})
        cls.ro_supplier = cls.env["res.partner"].create({"name": "RO Sawmill", "country_id": cls.env.ref("base.ro").id})
        cls.ua_supplier = cls.env["res.partner"].create({"name": "UA Timber", "country_id": cls.env.ref("base.ua").id})
        cls.customer = cls.env["res.partner"].create(
            {
                "name": "Furniture Shop",
                "email": "shop@example.com",
                "website": "https://shop.example.com",
                "street": "Str. Lemnului 1",
                "city": "Brasov",
                "country_id": cls.env.ref("base.ro").id,
            }
        )

    # helpers -----------------------------------------------------------------------------

    def _receipt(self, partner, product, lot_name, qty=1.0, statements=None, places=None):
        picking = self.env["stock.picking"].create(
            {
                "partner_id": partner.id,
                "picking_type_id": self.warehouse.in_type_id.id,
                "location_id": self.supplier_loc.id,
                "location_dest_id": self.stock.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_qty": qty,
                            "location_id": self.supplier_loc.id,
                            "location_dest_id": self.stock.id,
                        }
                    )
                ],
            }
        )
        if statements:
            picking.eudr_statement_ids = [Command.set(statements.ids)]
        if places:
            picking.eudr_production_place_ids = [Command.set(places.ids)]
        picking.action_confirm()
        picking.move_ids.move_line_ids.write({"lot_name": lot_name, "quantity": qty})
        picking.move_ids.picked = True
        return picking

    def _statement(self, reference, verification="VER-12345", partner=None):
        return self.env["eudr.statement"].create(
            {
                "reference": reference,
                "verification": verification,
                "partner_id": (partner or self.ro_supplier).id,
            }
        )

    def _place(self, **vals):
        values = {"name": "Plot 45A", "country_id": self.env.ref("base.ua").id, "geojson": json.dumps(POLYGON)}
        values.update(vals)
        return self.env["eudr.production.place"].create(values)

    def _move_done(self, product, lot, src, dest, qty=1.0):
        move = self.env["stock.move"].create(
            {
                "product_id": product.id,
                "product_uom_qty": qty,
                "location_id": src.id,
                "location_dest_id": dest.id,
            }
        )
        move._action_confirm()
        move._action_assign()
        if not move.move_line_ids:
            self.env["stock.move.line"].create(
                {
                    "move_id": move.id,
                    "product_id": product.id,
                    "location_id": src.id,
                    "location_dest_id": dest.id,
                    "quantity": qty,
                }
            )
        move.move_line_ids.write({"lot_id": lot.id, "quantity": qty})
        move.picked = True
        move._action_done()
        return move.move_line_ids

    def _report_text(self, report, records):
        html = self.env["ir.actions.report"]._render_qweb_html(report, records.ids)[0].decode()
        return " ".join(re.sub(r"<[^>]+>", " ", html).split())

    # tests -------------------------------------------------------------------------------

    def test_ca01_annex_headings(self):
        """CA1: wood headings of Annex I are loaded, chapter 49 is not."""
        codes = set(self.env["eudr.hs.code"].search([("commodity", "=", "wood")]).mapped("code"))
        expected = {f"44{n:02d}" for n in range(1, 22)} | {"47", "48"}
        expected |= {"94013100", "94014100", "94016100", "94016900", "94018000", "94019190"}
        expected |= {"940330", "940340", "940350", "940360", "940391", "94061000"}
        self.assertEqual(codes, expected)
        self.assertFalse([c for c in codes if c.startswith("49")])
        cubic = self.env["eudr.hs.code"].search([("supplementary_unit", "=", "MTQ")]).mapped("code")
        self.assertEqual(sorted(cubic), ["4403", "4406", "4407", "4408", "4412"])

    def test_ca02_product_requires_lots(self):
        """CA2: a relevant product needs its heading and lot tracking."""
        with self.assertRaises(ValidationError):
            self.env["product.product"].create(
                {
                    "name": "Board",
                    "type": "consu",
                    "is_storable": True,
                    "eudr_relevant": True,
                    "eudr_hs_code_id": self.hs_4407.id,
                }
            )
        with self.assertRaises(ValidationError):
            self.env["product.product"].create(
                {"name": "Board", "type": "consu", "is_storable": True, "tracking": "lot", "eudr_relevant": True}
            )
        exempt = self.env["product.product"].create(
            {
                "name": "Used pallet",
                "type": "consu",
                "is_storable": True,
                "eudr_relevant": True,
                "eudr_hs_code_id": self.hs_4407.id,
                "eudr_used_exempt": True,
            }
        )
        self.assertTrue(exempt.eudr_relevant)

    def test_ca03_block_or_warn_missing_data(self):
        """CA3: receipt without EUDR data is blocked; with 'warn' it is validated and flagged."""
        picking = self._receipt(self.ro_supplier, self.lumber, "L-BLOCK")
        with self.assertRaisesRegex(UserError, "Oak lumber 50 mm"):
            picking.button_validate()
        self.company.eudr_missing_policy = "warn"
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertEqual(picking.eudr_status, "missing")

    def test_ca03_non_relevant_not_checked(self):
        """CA3: products outside EUDR are never blocked."""
        picking = self._receipt(self.ro_supplier, self.screw, False)
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertEqual(picking.eudr_status, "na")

    def test_ca04_number_lengths(self):
        """CA4: reference max 14 characters, verification 5 to 35 characters."""
        with self.assertRaises(ValidationError):
            self._statement("26ROABCDEFGHIJK")  # 15
        with self.assertRaises(ValidationError):
            self._statement("26ROABCDEFGHIJ", verification="AB12")
        with self.assertRaises(ValidationError):
            self._statement("26ROABCDEFGHIJ", verification="X" * 36)
        self.assertTrue(self._statement("26ROABCDEFGHIJ", verification="VN-2026-ABC12"))

    def test_ca05_geojson_rules(self):
        """CA5: invalid JSON, LineString, polygons with holes and big points are refused."""
        with self.assertRaisesRegex(ValidationError, "not valid JSON"):
            self._place(geojson="{not json")
        with self.assertRaisesRegex(ValidationError, "LineString"):
            self._place(geojson=json.dumps({"type": "LineString", "coordinates": [[24.1, 45.6], [24.2, 45.7]]}))
        hole = {"type": "Polygon", "coordinates": POLYGON["coordinates"] * 2}
        with self.assertRaisesRegex(ValidationError, "holes"):
            self._place(geojson=json.dumps(hole))
        point = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [24.1, 45.6]}, "properties": {}}
        with self.assertRaisesRegex(ValidationError, "4 ha"):
            self._place(geojson=json.dumps(point), area_ha=5.0)
        self.assertTrue(self._place(geojson=json.dumps(point), area_ha=3.0))
        self.assertTrue(self._place(area_ha=12.0))

    def test_ca06_import_creates_draft_statement(self):
        """CA6: receipt from outside the EU with production places creates a draft import statement."""
        place = self._place()
        picking = self._receipt(self.ua_supplier, self.lumber, "L-UA", qty=2.0, places=place)
        picking.button_validate()
        statement = picking.eudr_statement_ids
        self.assertEqual(len(statement), 1)
        self.assertRecordValues(
            statement,
            [
                {
                    "source": "own",
                    "state": "draft",
                    "activity": "import",
                    "partner_id": self.ua_supplier.id,
                    "hs_code_id": self.hs_4407.id,
                    "species_scientific": "Quercus robur",
                    "net_mass_kg": 1400.0,
                    "supplementary_unit": "MTQ",
                    "supplementary_qty": 0.7,
                    "picking_id": picking.id,
                }
            ],
        )
        self.assertEqual(statement.production_place_ids, place)
        lot = picking.move_line_ids.lot_id
        self.assertEqual(lot.eudr_all_statement_ids, statement)
        self.assertEqual(lot.eudr_all_production_place_ids, place)
        with self.assertRaises(UserError):
            statement.action_mark_filed()
        statement.write({"reference": "26ROABCDEFGHIJ", "verification": "VN-2026-ABC12"})
        statement.action_mark_filed()
        self.assertEqual(statement.state, "filed")

    def test_ca06_net_mass_converts_line_uom(self):
        """CA6: a receipt line in dozens gives the net mass and volume of 12 units each."""
        dozen = self.env.ref("uom.product_uom_dozen")
        dozen.active = True
        picking = self._receipt(self.ua_supplier, self.lumber, "L-DZ", qty=1.0, places=self._place())
        picking.move_ids.move_line_ids.product_uom_id = dozen
        picking.button_validate()
        statement = picking.eudr_statement_ids
        self.assertAlmostEqual(statement.net_mass_kg, 12 * 700.0)
        self.assertAlmostEqual(statement.supplementary_qty, 12 * 0.35)

    def test_ca06_one_statement_per_species(self):
        """CA6: two products of the same heading but different species give two draft statements."""
        pine = self.env["product.product"].create(
            {
                "name": "Pine lumber",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "weight": 500.0,
                "eudr_relevant": True,
                "eudr_hs_code_id": self.hs_4407.id,
                "eudr_species_common": "Pine",
                "eudr_species_scientific": "Pinus sylvestris",
            }
        )
        picking = self._receipt(self.ua_supplier, self.lumber, "L-OAK", qty=1.0, places=self._place())
        pine_move = self.env["stock.move"].create(
            {
                "picking_id": picking.id,
                "product_id": pine.id,
                "product_uom_qty": 2.0,
                "location_id": self.supplier_loc.id,
                "location_dest_id": self.stock.id,
            }
        )
        pine_move._action_confirm()
        pine_move.move_line_ids.write({"lot_name": "L-PINE", "quantity": 2.0})
        pine_move.picked = True
        picking.button_validate()
        statements = picking.eudr_statement_ids
        self.assertEqual(len(statements), 2)
        self.assertEqual(set(statements.mapped("species_scientific")), {"Quercus robur", "Pinus sylvestris"})
        pine_statement = statements.filtered(lambda s: s.species_scientific == "Pinus sylvestris")
        self.assertAlmostEqual(pine_statement.net_mass_kg, 2 * pine.weight)

    def test_ca06_volume_from_cubic_meter_uom(self):
        """CA6: a product sold in m³ gives its volume by conversion, not by product volume."""
        cubic_meter = self.env.ref("uom.product_uom_cubic_meter")
        cubic_meter.active = True
        beams = self.env["product.product"].create(
            {
                "name": "Spruce beams",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "uom_id": cubic_meter.id,
                "weight": 450.0,
                "eudr_relevant": True,
                "eudr_hs_code_id": self.hs_4407.id,
            }
        )
        picking = self._receipt(self.ua_supplier, beams, "L-M3", qty=3.0, places=self._place())
        picking.button_validate()
        self.assertEqual(picking.move_line_ids.eudr_volume_m3, 3.0)
        self.assertEqual(picking.eudr_statement_ids.supplementary_qty, 3.0)
        self.assertEqual(picking.eudr_statement_ids.net_mass_kg, 1350.0)

    def test_ca07_production_inherits_statements(self):
        """CA7: a lot produced from L1 (DDS A) and L2 (DDS B) shows both statements."""
        dds_a = self._statement("26ROAAAAAAAAAA")
        dds_b = self._statement("26ROBBBBBBBBBB")
        for name, dds in (("L1", dds_a), ("L2", dds_b)):
            self._receipt(self.ro_supplier, self.lumber, name, statements=dds).button_validate()
        lots = self.env["stock.lot"].search([("name", "in", ("L1", "L2")), ("product_id", "=", self.lumber.id)])
        self.assertEqual(len(lots), 2)
        consumed = self.env["stock.move.line"]
        for lot in lots:
            consumed |= self._move_done(self.lumber, lot, self.stock, self.production_loc)
        finished_lot = self.env["stock.lot"].create({"name": "T1", "product_id": self.table.id})
        produced = self._move_done(self.table, finished_lot, self.production_loc, self.stock)
        produced.consume_line_ids = [Command.set(consumed.ids)]
        finished_lot.invalidate_recordset()
        self.assertEqual(finished_lot.eudr_all_statement_ids, dds_a | dds_b)
        self.assertFalse(finished_lot.eudr_statement_ids)

    def _sell_table(self, dds):
        lot = self.env["stock.lot"].create(
            {"name": "T-SALE", "product_id": self.table.id, "eudr_statement_ids": dds.ids}
        )
        self.env["stock.quant"]._update_available_quantity(self.table, self.stock, 1.0, lot_id=lot)
        order = self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "order_line": [Command.create({"product_id": self.table.id, "product_uom_qty": 1.0})],
            }
        )
        order.action_confirm()
        delivery = order.picking_ids
        delivery.move_ids.move_line_ids.write({"lot_id": lot.id, "quantity": 1.0})
        delivery.move_ids.picked = True
        delivery.button_validate()
        self.assertEqual(delivery.state, "done")
        invoice = order._create_invoices()
        return delivery, invoice

    def test_ca08_printed_on_delivery_and_invoice(self):
        """CA8: the delivery slip and the invoice print the DDS reference and verification number."""
        dds = self._statement("26ROPRINTPRINT", verification="VN-PRINT-1")
        delivery, invoice = self._sell_table(dds)
        label = "EUDR DDS: 26ROPRINTPRINT / VN-PRINT-1"
        self.assertTrue(label in self._report_text("stock.report_deliveryslip", delivery), "missing on delivery slip")
        self.assertEqual(invoice.eudr_statement_ids, dds)
        self.assertTrue(label in self._report_text("account.report_invoice", invoice), "missing on invoice")

    def test_ca08_invoice_for_user_without_stock_rights(self):
        """CA8: an accountant without stock rights still gets the statements of the invoice."""
        dds = self._statement("26ROACCOUNT001", verification="VN-ACC-1")
        _delivery, invoice = self._sell_table(dds)
        accountant = self.env["res.users"].create(
            {
                "name": "Accountant",
                "login": "eudr_accountant",
                "group_ids": [Command.set([self.env.ref("account.group_account_invoice").id])],
            }
        )
        self.assertFalse(accountant.has_group("stock.group_stock_user"))
        invoice_as_accountant = invoice.with_user(accountant)
        invoice_as_accountant.invalidate_recordset(["eudr_statement_ids"])
        self.assertEqual(invoice_as_accountant.eudr_statement_ids, dds)

    def test_ca08_nothing_for_other_products(self):
        """CA8: nothing is printed for products outside EUDR."""
        picking = self._receipt(self.ro_supplier, self.screw, False)
        picking.button_validate()
        self.assertFalse("EUDR DDS" in self._report_text("stock.report_deliveryslip", picking))

    def test_ca09_register(self):
        """CA9: the register lists receipts and deliveries with partner data and references."""
        dds = self._statement("26ROREGISTER01")
        receipt = self._receipt(self.ro_supplier, self.lumber, "L-REG", statements=dds)
        receipt.button_validate()
        delivery, _invoice = self._sell_table(dds)
        action = self.env.ref("deltatech_eudr.eudr_register_action")
        domain = eval(action.domain)  # noqa: S307 # pylint: disable=eval-used
        lines = self.env["stock.move.line"].search(domain)
        self.assertIn(receipt.move_line_ids, lines)
        out_line = delivery.move_line_ids
        self.assertIn(out_line, lines)
        self.assertEqual(out_line.eudr_statement_ids, dds)
        self.assertEqual(out_line.eudr_partner_email, "shop@example.com")
        self.assertEqual(out_line.eudr_partner_website, "https://shop.example.com")
        self.assertIn("Brasov", out_line.eudr_partner_street)
        self.assertAlmostEqual(receipt.move_line_ids.eudr_volume_m3, 0.35)
        self.assertNotIn(self.screw, lines.product_id)
        export = lines.export_data(["product_id", "lot_id", "picking_partner_id", "eudr_statement_ids"])
        self.assertTrue(export["datas"])

    def test_ca10_no_delete_when_used(self):
        """CA10: a statement linked to lots cannot be deleted, only archived."""
        dds = self._statement("26RODELETE0001")
        self._receipt(self.ro_supplier, self.lumber, "L-DEL", statements=dds).button_validate()
        with self.assertRaises(UserError):
            dds.unlink()
        dds.active = False
        self.assertFalse(dds.active)
        free = self._statement("26ROFREE000001")
        free.unlink()

    def _set_credentials(self):
        self.company.sudo().write(
            {
                "eudr_traces_username": "terrabit-test",
                "eudr_traces_auth_key": "k" * 40,
                "eudr_traces_client_id": "eudr-test",
            }
        )

    def _mock_post(self, status=200, content=USABLE):
        response = MagicMock(status_code=status, content=content)
        return patch("odoo.addons.deltatech_eudr.models.traces_client.requests.post", return_value=response)

    def test_ca11_verify_in_traces(self):
        """CA11: the TRACES check stores the result; 'not found' is flagged."""
        self._set_credentials()
        dds = self._statement("26ROVERIFY0001", verification="VN-VERIFY-1")
        with self._mock_post(content=USABLE) as post:
            dds.action_verify_traces()
        body = post.call_args.kwargs["data"].decode()
        self.assertIn("<verify:referenceNumber>26ROVERIFY0001</verify:referenceNumber>", body)
        self.assertIn("PasswordDigest", body)
        self.assertIn("<base:WebServiceClientId>eudr-test</base:WebServiceClientId>", body)
        self.assertIn("acceptance.eudr", post.call_args.args[0])
        self.assertEqual(dds.verify_result, "EXISTING_USABLE")
        self.assertEqual(dds.verify_status, "AVAILABLE")
        self.assertTrue(dds.verify_date)
        with self._mock_post(content=NOT_FOUND):
            dds.action_verify_traces()
        self.assertEqual(dds.verify_result, "NON_EXISTENT")
        problems = self.env["eudr.statement"].search([("verify_result", "in", ("NON_EXISTENT", "EXISTING_NON_USABLE"))])
        self.assertIn(dds, problems)

    def test_ca11_receipt_flags_traces_problem(self):
        """CA11: a receipt using a statement not found in TRACES gets the TRACES problem status."""
        self._set_credentials()
        dds = self._statement("26ROVERIFY0003", verification="VN-VERIFY-3")
        picking = self._receipt(self.ro_supplier, self.lumber, "L-TRACES", qty=1.0, statements=dds)
        picking.button_validate()
        self.assertEqual(picking.eudr_status, "ok")
        with self._mock_post(content=NOT_FOUND):
            dds.action_verify_traces()
        picking.invalidate_recordset(["eudr_status"])
        self.assertEqual(picking.eudr_status, "problem")

    def test_ca12_unexpected_traces_result(self):
        """CA12: an unknown result from TRACES gives a readable message, not a traceback."""
        self._set_credentials()
        dds = self._statement("26ROVERIFY0004", verification="VN-VERIFY-4")
        with (
            self._mock_post(content=NOT_FOUND.replace(b"NON_EXISTENT", b"SOMETHING_NEW")),
            self.assertRaisesRegex(UserError, "SOMETHING_NEW"),
        ):
            dds.action_verify_traces()

    def test_ca12_verify_errors(self):
        """CA12: missing credentials and a refused key give a readable message."""
        dds = self._statement("26ROVERIFY0002", verification="VN-VERIFY-2")
        with self.assertRaisesRegex(UserError, "credentials are missing"):
            dds.action_verify_traces()
        self._set_credentials()
        with self._mock_post(status=401, content=b""), self.assertRaisesRegex(UserError, "authentication refused"):
            dds.action_verify_traces()

    def test_stock_user_enters_reference(self):
        """A stock user can enter the supplier's references on the receipt form."""
        user = self.env["res.users"].create(
            {
                "name": "Storekeeper",
                "login": "eudr_storekeeper",
                "group_ids": [Command.set([self.env.ref("stock.group_stock_user").id])],
            }
        )
        picking = self._receipt(self.ro_supplier, self.lumber, "L-FORM")
        picking.with_user(user).write(
            {
                "eudr_statement_ids": [
                    Command.create(
                        {"reference": "26ROFORM000001", "verification": "VN-FORM-01", "partner_id": self.ro_supplier.id}
                    )
                ]
            }
        )
        picking.with_user(user).button_validate()
        lot = picking.move_line_ids.lot_id
        self.assertEqual(lot.eudr_all_statement_ids.reference, "26ROFORM000001")
