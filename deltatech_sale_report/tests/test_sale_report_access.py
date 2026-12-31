from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestSaleReportEmailAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        group_user = cls.env.ref("base.group_user")
        cls.salesman = cls.env["res.users"].create(
            {
                "name": "Salesman",
                "login": "dt4091_salesman",
                "group_ids": [(6, 0, [group_user.id, cls.env.ref("sales_team.group_sale_salesman").id])],
            }
        )
        cls.manager = cls.env["res.users"].create(
            {
                "name": "Manager",
                "login": "dt4091_manager",
                "group_ids": [(6, 0, [group_user.id, cls.env.ref("sales_team.group_sale_manager").id])],
            }
        )
        partner = cls.env["res.partner"].create({"name": "Test Client", "email": "client@example.com"})
        product = cls.env["product.product"].create({"name": "Test Prod", "type": "consu", "list_price": 10})
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "user_id": cls.salesman.id,
                "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": 1})],
            }
        )
        cls.order.action_confirm()

    def _lines(self, user):
        return self.env["sale.report"].with_user(user).search([("order_reference", "=", f"sale.order,{self.order.id}")])

    def test_manager_reads_email(self):
        lines = self._lines(self.manager)
        self.assertTrue(lines)
        self.assertEqual(lines[0].partner_email, "client@example.com")

    def test_salesman_report_still_works(self):
        lines = self._lines(self.salesman)
        self.assertTrue(lines)
        self.assertTrue(lines[0].price_total)

    def test_salesman_cannot_read_email(self):
        lines = self._lines(self.salesman)
        with self.assertRaises(AccessError):
            lines[0].read(["partner_email"])

    def test_salesman_cannot_filter_or_group_by_email(self):
        report = self.env["sale.report"].with_user(self.salesman)
        with self.assertRaises(AccessError):
            report.search([("partner_email", "ilike", "example")])
        with self.assertRaises(AccessError):
            report.formatted_read_group([], groupby=["partner_email"], aggregates=["price_total:sum"])
