# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests import tagged

from odoo.addons.point_of_sale.tests.common import TestPoSCommon


@tagged("post_install", "-at_install")
class TestPosAnalysisVat(TestPoSCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.basic_config
        cls.tax_vat = cls.env["account.tax"].create(
            {
                "name": "VAT 21%",
                "amount_type": "percent",
                "amount": 21.0,
                "type_tax_use": "sale",
                "sequence": 10,
                "company_id": cls.env.company.id,
            }
        )
        # A fixed tax such as the green tax must never be picked up as the VAT rate.
        cls.tax_fixed = cls.env["account.tax"].create(
            {
                "name": "Green tax",
                "amount_type": "fixed",
                "amount": 3.5,
                "type_tax_use": "sale",
                "sequence": 1,
                "company_id": cls.env.company.id,
            }
        )
        cls.product_vat = cls.create_product(
            "Product with VAT", cls.categ_basic, 100.0, tax_ids=(cls.tax_fixed | cls.tax_vat).ids
        )

    def test_vat_dimension_on_pos_report(self):
        self.open_new_session()
        # An order is only invoiced once it is paid, so the payment has to be part of the
        # order data - the total is taken from the order data itself.
        invoiced_args = {
            "pos_order_lines_ui_args": [(self.product_vat, 2)],
            "customer": self.partner_a,
            "is_invoiced": True,
            "uuid": "receipt-invoiced",
        }
        total = self.create_ui_order_data(**invoiced_args)["amount_total"]
        invoiced_args["payments"] = [(self.cash_pm1, total)]
        orders = self._create_orders(
            [
                {"pos_order_lines_ui_args": [(self.product_vat, 1)], "uuid": "receipt-only"},
                invoiced_args,
            ]
        )
        # The reports are SQL views, so pending ORM values have to reach the database first.
        self.env.flush_all()
        report = self.env["report.pos.order"]

        plain = report.search([("order_id", "=", orders["receipt-only"].id)])
        self.assertEqual(len(plain), 1, "One report line per order line")
        self.assertEqual(plain.vat_tax_id, self.tax_vat, "The percentage tax must be reported as VAT")
        self.assertEqual(plain.vat_tax_group_id, self.tax_vat.tax_group_id)
        self.assertFalse(plain.invoiced)

        invoiced = report.search([("order_id", "=", orders["receipt-invoiced"].id)])
        self.assertEqual(len(invoiced), 1)
        self.assertEqual(invoiced.vat_tax_id, self.tax_vat)
        self.assertTrue(invoiced.invoiced, "The receipt is flagged as invoiced, so it can be filtered out")

        # The same turnover must not be reported twice: the invoice issued for a fiscal
        # receipt is flagged, so it can be excluded from the invoice analysis.
        # sudo(): deltatech_restrict_reports gates this report behind a dedicated group that
        # the test user is not part of; this test cares about the report's data, not access control.
        invoice_report = (
            self.env["account.invoice.report"]
            .sudo()
            .search([("move_id", "=", orders["receipt-invoiced"].account_move.id)])
        )
        self.assertTrue(invoice_report.is_fiscal_receipt)
        self.assertEqual(invoice_report.vat_tax_id, self.tax_vat)


@tagged("post_install", "-at_install")
class TestPosAnalysisVatFiscalPosition(TestPoSCommon):
    """The VAT dimension follows the order's fiscal position, not the product's tax.

    The POS front end keeps the product's original taxes on the order line (tax_ids) and
    applies the fiscal position only when computing the amounts, so the orders below are
    built the same way: original tax on the line, fiscal position on the order.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.basic_config
        company = cls.env.company
        cls.tax_vat = cls.env["account.tax"].create(
            {
                "name": "VAT 21%",
                "amount_type": "percent",
                "amount": 21.0,
                "type_tax_use": "sale",
                "company_id": company.id,
            }
        )
        cls.tax_group_exempt = cls.env["account.tax.group"].create({"name": "VAT 0%", "company_id": company.id})
        cls.fpos_exempt = cls.env["account.fiscal.position"].create({"name": "Exempt", "company_id": company.id})
        cls.tax_exempt = cls.env["account.tax"].create(
            {
                "name": "VAT exempt",
                "amount_type": "percent",
                "amount": 0.0,
                "type_tax_use": "sale",
                "tax_group_id": cls.tax_group_exempt.id,
                "company_id": company.id,
                "fiscal_position_ids": [(6, 0, cls.fpos_exempt.ids)],
                "original_tax_ids": [(6, 0, cls.tax_vat.ids)],
            }
        )
        # A fiscal position without taxes drops every tax bound to a fiscal position
        # (Odoo 19 map_tax): the 21% VAT is bound to a domestic position, so a sale under
        # this one carries no VAT at all.
        cls.fpos_domestic = cls.env["account.fiscal.position"].create({"name": "Domestic", "company_id": company.id})
        cls.tax_vat.fiscal_position_ids = cls.fpos_domestic
        cls.fpos_no_tax = cls.env["account.fiscal.position"].create({"name": "No tax", "company_id": company.id})
        cls.product_vat = cls.create_product("Product with VAT", cls.categ_basic, 100.0, tax_ids=cls.tax_vat.ids)

    def _create_order(self, fiscal_position, uuid):
        """Order as sent by the POS front end: original tax on the line, mapped amounts."""
        order_data = self.create_ui_order_data([(self.product_vat, 1)], uuid=uuid)
        order_data["fiscal_position_id"] = fiscal_position.id
        line = order_data["lines"][0][2]
        line["tax_ids"] = [(6, 0, self.tax_vat.ids)]
        line["price_subtotal_incl"] = line["price_subtotal"]
        order_data["amount_tax"] = 0.0
        order_data["amount_total"] = line["price_subtotal"]
        order_data["amount_paid"] = line["price_subtotal"]
        order_data["payment_ids"][0][2]["amount"] = line["price_subtotal"]
        order_id = self.env["pos.order"].sync_from_ui([order_data])["pos.order"][0]["id"]
        return self.env["pos.order"].browse(order_id)

    def _report_line(self, order):
        self.env.flush_all()
        report_line = self.env["report.pos.order"].search([("order_id", "=", order.id)])
        self.assertEqual(len(report_line), 1)
        return report_line

    def test_fiscal_position_maps_vat_to_exempt(self):
        self.open_new_session()
        order = self._create_order(self.fpos_exempt, "receipt-exempt")
        self.assertEqual(order.lines.tax_ids, self.tax_vat, "The line keeps the product's original tax")

        report_line = self._report_line(order)
        self.assertEqual(report_line.vat_tax_id, self.tax_exempt, "The mapped tax is the VAT of the sale")
        self.assertEqual(report_line.vat_tax_group_id, self.tax_group_exempt)

    def test_fiscal_position_removes_vat(self):
        self.open_new_session()
        order = self._create_order(self.fpos_no_tax, "receipt-no-tax")

        report_line = self._report_line(order)
        self.assertFalse(report_line.vat_tax_id, "A tax removed by the fiscal position is not reported as VAT")
        self.assertFalse(report_line.vat_tax_group_id)

    def test_later_mapping_change_keeps_history(self):
        self.open_new_session()
        order = self._create_order(self.fpos_exempt, "receipt-history")
        self.assertEqual(order.lines.vat_tax_id, self.tax_exempt)

        # The mapping is changed after the sale: the VAT of the past sale stays as it was.
        self.tax_exempt.original_tax_ids = False
        self.env.flush_all()
        self.assertEqual(order.lines.vat_tax_id, self.tax_exempt)
        self.assertEqual(self._report_line(order).vat_tax_id, self.tax_exempt)
