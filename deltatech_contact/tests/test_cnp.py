# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields
from odoo.exceptions import ValidationError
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


class TestCNPRules(TransactionCase):
    def test_check_single_cnp_nondigit(self):
        partner = self.env["res.partner"]
        self.assertFalse(partner.check_single_cnp("A234567890123"))
        self.assertFalse(partner.check_single_cnp("1850101 23450"))
        self.assertTrue(partner.check_single_cnp(""))

    def test_typed_cnp_not_rewritten(self):
        form = Form(self.env["res.partner"])
        form.name = "T"
        form.cnp = "1850101123459"
        self.assertEqual(form.cnp, "1850101123459")
        form.cnp = "185010112345"
        self.assertEqual(form.cnp, "185010112345")
        with self.assertRaises(ValidationError):
            form.save()

    def test_partial_or_invalid_date_cnp(self):
        form = Form(self.env["res.partner"])
        form.name = "T"
        for cnp in ("18501011", "1850101123", "1851301123456", "A850101"):
            form.cnp = cnp
            self.assertEqual(form.cnp, cnp)

    def test_century_and_gender(self):
        form = Form(self.env["res.partner"])
        form.name = "T"
        for cnp, year, gender in (
            ("1850101", 1985, "male"),
            ("2850101", 1985, "female"),
            ("3850101", 1885, "male"),
            ("4850101", 1885, "female"),
            ("5050101", 2005, "male"),
            ("6050101", 2005, "female"),
        ):
            form.cnp = cnp
            self.assertEqual(form.birthdate.year, year, cnp)
            self.assertEqual(form.gender, gender, cnp)
        form.birthdate = fields.Date.to_date("1990-02-03")
        form.cnp = "7850101"
        self.assertEqual(form.gender, "male")
        self.assertEqual(form.birthdate.year, 1990)

    def test_birthdate_edit_valid_cnp(self):
        form = Form(self.env["res.partner"])
        form.name = "T"
        form.cnp = "5000101015977"
        self.assertEqual(form.cnp, "5000101015977")
        form.birthdate = fields.Date.to_date("2000-02-02")
        self.assertTrue(form.cnp.startswith("5000202"))
        self.assertTrue(self.env["res.partner"].check_single_cnp(form.cnp))

    def test_create_invalid_cnp(self):
        Partner = self.env["res.partner"]
        with self.assertRaises(ValidationError):
            Partner.create({"name": "C", "cnp": "1850101123450"})
        partner = Partner.with_context(install_mode=True).create({"name": "C", "cnp": "1850101123450"})
        self.assertFalse(partner.cnp)

    def test_popup_view_has_person_group(self):
        arch = self.env["res.partner"].get_view(view_type="form")["arch"]
        self.assertIn('name="cnp"', arch)
