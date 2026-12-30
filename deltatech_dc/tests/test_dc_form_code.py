# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import runpy

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import file_path, html2plaintext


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

    def test_migration(self):
        """The old code is kept only where the field did not exist before."""
        migrate = runpy.run_path(file_path("deltatech_dc/migrations/20.0.1.2.0/post-migrate.py"))["migrate"]
        company = self.env.company
        company.dc_form_code = "QF-01"
        for version, expected in (
            ("19.0.1.2.0", False),
            ("20.0.1.1.0", "F(PP 7.5/4.4.6-01)03"),
            ("19.0.1.1.1", "F(PP 7.5/4.4.6-01)03"),
        ):
            with self.subTest(version=version):
                self.company_b.dc_form_code = False
                self.env.flush_all()
                migrate(self.env.cr, version)
                self.env.invalidate_all()
                self.assertEqual(self.company_b.dc_form_code, expected)
                self.assertEqual(company.dc_form_code, "QF-01")
