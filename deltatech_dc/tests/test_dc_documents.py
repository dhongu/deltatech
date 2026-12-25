# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import html2plaintext


@tagged("post_install", "-at_install")
class TestDCDocuments(TransactionCase):
    """Declarations are issued only for goods the company delivers or invoices to customers."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "DC Partner"})
        cls.product = cls.env["product.product"].create({"name": "DC Goods", "type": "consu", "is_storable": True})
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)

    def _picking(self, picking_type, location=None, location_dest=None):
        vals = {
            "picking_type_id": picking_type.id,
            "partner_id": self.partner.id,
            "move_ids": [
                (0, 0, {"product_id": self.product.id, "product_uom_qty": 1, "product_uom": self.product.uom_id.id})
            ],
        }
        if location:
            vals["location_id"] = location.id
        if location_dest:
            vals["location_dest_id"] = location_dest.id
        picking = self.env["stock.picking"].create(vals)
        picking.action_confirm()
        picking.move_ids.quantity = 1
        picking.move_ids.picked = True
        picking._action_done()
        return picking

    def _move(self, move_type, post=True):
        move = self.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": self.partner.id,
                "invoice_date": "2021-01-01",
                "invoice_line_ids": [(0, 0, {"product_id": self.product.id, "quantity": 1, "price_unit": 10})],
            }
        )
        if post:
            move.action_post()
        return move

    def _assert_refused(self, report, records):
        count = self.env["deltatech.dc"].search_count([])
        with self.assertRaises(UserError):
            self.env["ir.actions.report"]._render_qweb_html(report, records.ids)
        self.assertEqual(self.env["deltatech.dc"].search_count([]), count)

    def _assert_pickings_refused(self, picking):
        self._assert_refused("deltatech_dc.report_dc_picking", picking)
        self._assert_refused("deltatech_dc.report_dc_form_2", picking)

    def test_receipt_and_customer_return(self):
        self._assert_pickings_refused(self._picking(self.warehouse.in_type_id))
        customers = self.env.ref("stock.stock_location_customers")
        self._assert_pickings_refused(self._picking(self.warehouse.in_type_id, customers, self.warehouse.lot_stock_id))

    def test_vendor_return(self):
        """A return to a vendor uses an outgoing operation type, but it is not a delivery."""
        suppliers = self.env.ref("stock.stock_location_suppliers")
        picking = self._picking(self.warehouse.out_type_id, self.warehouse.lot_stock_id, suppliers)
        self._assert_pickings_refused(picking)

    def test_internal_transfer(self):
        stock = self.warehouse.lot_stock_id
        shelf = self.env["stock.location"].create({"name": "DC Shelf", "location_id": stock.id})
        self._assert_pickings_refused(self._picking(self.warehouse.int_type_id, stock, shelf))

    def test_inter_company_delivery(self):
        transit = self.env.ref("stock.stock_location_inter_company")
        transit.active = True
        picking = self._picking(self.warehouse.out_type_id, self.warehouse.lot_stock_id, transit)
        values = self.env["report.deltatech_dc.report_dc_picking"]._get_report_values(picking.ids)
        self.assertEqual(values["docs"].product_id, self.product)

    def test_mixed_selection_prints_only_deliveries(self):
        receipt = self._picking(self.warehouse.in_type_id)
        delivery = self._picking(self.warehouse.out_type_id)
        values = self.env["report.deltatech_dc.report_dc_form_2"]._get_report_values((receipt | delivery).ids)
        self.assertEqual(values["docs"], delivery)
        html = self.env["ir.actions.report"]._render_qweb_html(
            "deltatech_dc.report_dc_form_2", (receipt | delivery).ids
        )[0]
        text = html2plaintext(html)
        self.assertIn(delivery.name, text)
        self.assertNotIn(receipt.name, text)

    def test_other_accounting_documents(self):
        for move_type in ("in_invoice", "in_refund", "out_refund"):
            with self.subTest(move_type=move_type):
                self._assert_refused("deltatech_dc.report_dc_invoice", self._move(move_type))
        self._assert_refused("deltatech_dc.report_dc_invoice", self._move("out_invoice", post=False))

    def test_sale_receipt(self):
        receipt = self._move("out_receipt")
        values = self.env["report.deltatech_dc.report_dc_invoice"]._get_report_values(receipt.ids)
        self.assertEqual(values["docs"].product_id, self.product)

    def test_quality_references_are_text(self):
        self.product.write({"data_sheet": "FT-14/2025", "technical_specification": "ST 3"})
        dc = self.env["deltatech.dc"].create({"product_id": self.product.id})
        html = self.env["ir.actions.report"]._render_qweb_html("deltatech_dc.report_dc", dc.ids)[0]
        text = html2plaintext(html)
        self.assertIn("FT-14/2025", text)
        self.assertIn("ST 3", text)

    def test_form_2_prints_expiration_date(self):
        product = self.env["product.product"].create(
            {
                "name": "DC Food",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "use_expiration_date": True,
            }
        )
        lot = self.env["stock.lot"].create(
            {
                "name": "DC-EXP",
                "product_id": product.id,
                "expiration_date": "2031-05-20 12:00:00",
                "use_date": "2030-01-10 12:00:00",
            }
        )
        stock = self.warehouse.lot_stock_id
        self.env["stock.quant"]._update_available_quantity(product, stock, 1, lot_id=lot)
        self.product = product
        picking = self._picking(self.warehouse.out_type_id)
        self.assertEqual(picking.move_ids.lot_ids, lot)
        html = self.env["ir.actions.report"]._render_qweb_html("deltatech_dc.report_dc_form_2", picking.ids)[0]
        text = html2plaintext(html)
        self.assertIn("2031", text)
        self.assertNotIn("2030", text)
