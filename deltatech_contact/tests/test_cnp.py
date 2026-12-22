# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields
from odoo.tests import Form
from odoo.tests.common import TransactionCase


class TestCNP(TransactionCase):
    def setUp(self):
        super().setUp()

    def test_create_partner(self):
        form_partner = Form(self.env["res.partner"])
        form_partner.name = "Test"
        form_partner.birthdate = fields.Date.today()
        form_partner.cnp = "5000101015977"
        form_partner.save()

    def test_search_partner(self):
        # 20.0: is_company e calculat (entitate comerciala + VAT), nu se mai scrie direct
        values = {"name": "Test 2", "vat": "RO20603502"}
        self.env["res.partner"].create(values)

        partner = self.env["res.partner"].name_search("20603502")
        self.assertEqual(partner[0][1], "Test 2")

    def test_personal_data_individual_from_contacts(self):
        # 20.0 (#4314): Contacts opens new partners with default_is_company=True and
        # there is no person/company toggle; the Personal Data must stay editable for
        # an individual without an employer.
        partner_model = self.env["res.partner"].with_context(default_is_company=True)
        form_partner = Form(partner_model, view="base.view_partner_form")
        form_partner.name = "Ion Popescu"
        form_partner.cnp = "5000101015977"
        form_partner.id_series = "XX"
        form_partner.id_nr = "123456"
        partner = form_partner.save()
        self.assertEqual(partner.cnp, "5000101015977")
        self.assertFalse(partner.parent_id)

    def test_personal_data_hidden_for_company(self):
        partner_model = self.env["res.partner"].with_context(default_is_company=True)
        form_partner = Form(partner_model, view="base.view_partner_form")
        form_partner.name = "Test Company SRL"
        form_partner.vat = "RO20603502"
        self.assertTrue(form_partner.is_company)
        with self.assertRaises(AssertionError):
            form_partner.cnp = "5000101015977"

    def test_personal_data_individual_simple_form(self):
        partner_model = self.env["res.partner"].with_context(default_is_company=True)
        form_partner = Form(partner_model, view="base.view_partner_simple_form")
        form_partner.name = "Maria Ionescu"
        form_partner.email = "maria.ionescu@example.com"
        form_partner.cnp = "2000101015971"
        partner = form_partner.save()
        self.assertEqual(partner.cnp, "2000101015971")
