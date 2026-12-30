# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import html2plaintext


@tagged("post_install", "-at_install")
class TestDCFormCode(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_b = cls.env["res.company"].create({"name": "DC Form Company"})
        cls.env.user.company_ids |= cls.company_b
        cls.product = cls.env["product.product"].create(
            {"name": "DC Form Product", "type": "consu", "is_storable": True, "tracking": "lot"}
        )

    def _print(self, company):
        lot = self.env["stock.lot"].create(
            {"name": f"DC-FORM-{company.id}", "product_id": self.product.id, "company_id": company.id}
        )
        html = self.env["ir.actions.report"]._render_qweb_html("deltatech_dc.report_dc_lot", lot.ids)[0]
        return html.decode(), html2plaintext(html)

    def test_new_company_has_no_code(self):
        self.assertFalse(self.company_b.dc_form_code)
        html, text = self._print(self.company_b)
        self.assertIn("DC-FORM-", text)
        self.assertNotIn("PP 7.5", text)
        self.assertNotIn('id="form_code"', html)

    def test_code_of_the_declaration_company(self):
        self.env.company.dc_form_code = "QF-01"
        self.company_b.dc_form_code = "QF-02"
        text = self._print(self.company_b)[1]
        self.assertIn("QF-02", text)
        self.assertNotIn("QF-01", text)
        self.assertIn("QF-01", self._print(self.env.company)[1])
