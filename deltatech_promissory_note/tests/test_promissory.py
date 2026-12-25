# ©  2015-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, new_test_user, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install", "promissory")
class TestPromissoryNote(TransactionCase):
    def setUp(self):
        super().setUp()
        self.partner_a = self.env["res.partner"].create({"name": "TestA"})
        self.partner_b = self.env["res.partner"].create({"name": "TestB"})
        self.company_partner = self.env.company.partner_id
        # The form requires both banks (the note is printed with them).
        self.bank_name = "TEST Bank"

    def _new_note(self, note_type, partner):
        promissory_note = Form(self.env["promissory.note"])
        promissory_note.name = "Test"
        promissory_note.date_due = "2020-03-18"
        promissory_note.type = note_type
        if note_type == "vendor":
            promissory_note.beneficiary_id = partner
        else:
            promissory_note.issuer_id = partner
        promissory_note.amount = 1000
        promissory_note.currency_id = self.env.ref("base.EUR")
        promissory_note.acc_issuer = "XXX"
        promissory_note.acc_beneficiary = "XXX"
        promissory_note.bank_issuer = self.bank_name
        promissory_note.bank_beneficiary = self.bank_name
        promissory_note.is_last_bo = True
        return promissory_note.save()

    def test_promissory_note_vendor(self):
        """A vendor note is issued by the company to the supplier."""
        promissory_note = self._new_note("vendor", self.partner_b)
        self.assertEqual(promissory_note.issuer_id, self.company_partner)
        self.assertEqual(promissory_note.beneficiary_id, self.partner_b)

        promissory_note.action_cashed()
        self.assertEqual(promissory_note.state, "cashed")

    def test_promissory_note_customer(self):
        """A customer note is issued by the customer to the company."""
        promissory_note = self._new_note("customer", self.partner_a)
        self.assertEqual(promissory_note.issuer_id, self.partner_a)
        self.assertEqual(promissory_note.beneficiary_id, self.company_partner)

        promissory_note.action_cashed()
        self.assertEqual(promissory_note.state, "cashed")

        promissory_note.action_not_cashed()
        self.assertEqual(promissory_note.state, "not_cashed")
        promissory_note.action_cancel()
        self.assertEqual(promissory_note.state, "cancel")

    def test_last_note_cashed_notifies_bo_users(self):
        """Cashing the last note of an agreement notifies the users of the BO notifications group."""
        notified = new_test_user(
            self.env, login="test_bo_notified", groups="base.group_user,deltatech_promissory_note.bo_notifications"
        )
        not_notified = new_test_user(self.env, login="test_bo_other", groups="base.group_user")
        promissory_note = self._new_note("customer", self.partner_a)

        promissory_note.action_cashed()

        notification = promissory_note.message_ids.filtered(lambda message: "BO - the last" in (message.subject or ""))
        self.assertEqual(len(notification), 1)
        self.assertIn(notified.partner_id, notification.partner_ids)
        self.assertNotIn(not_notified.partner_id, notification.partner_ids)

    def test_amount_must_be_positive(self):
        with self.assertRaises(ValidationError):
            self._new_note("customer", self.partner_a).amount = 0

    def test_partner_bank_filled_and_cleared(self):
        """The account and bank name come from the partner's first bank account and are cleared
        when the new partner has none."""
        bank_account = self.env["res.partner.bank"].create(
            {"partner_id": self.partner_b.id, "account_number": "RO49AAAA1B31007593840000", "bank_name": "TEST Bank B"}
        )
        note = Form(self.env["promissory.note"])
        note.type = "vendor"
        note.beneficiary_id = self.partner_b
        self.assertEqual(note.acc_beneficiary, bank_account.account_number)
        self.assertEqual(note.bank_beneficiary, "TEST Bank B")
        note.beneficiary_id = self.partner_a
        self.assertFalse(note.acc_beneficiary)
        self.assertFalse(note.bank_beneficiary)

    def test_action_cashed_on_several_notes(self):
        """Cashing several notes at once works and notifies for each last note."""
        notified = new_test_user(
            self.env, login="test_bo_multi", groups="base.group_user,deltatech_promissory_note.bo_notifications"
        )
        notes = self._new_note("customer", self.partner_a) | self._new_note("vendor", self.partner_b)
        notes.action_cashed()
        self.assertEqual(notes.mapped("state"), ["cashed", "cashed"])
        for note in notes:
            messages = note.message_ids.filtered(lambda message: "BO - the last" in (message.subject or ""))
            self.assertIn(notified.partner_id, messages.partner_ids)

    def test_cashed_fills_amount_and_date(self):
        """Set Cashed fills the cashed data; the notification has the formatted amount."""
        new_test_user(
            self.env, login="test_bo_fill", groups="base.group_user,deltatech_promissory_note.bo_notifications"
        )
        note = self._new_note("customer", self.partner_a)
        note.action_cashed()
        self.assertEqual(note.cashed_amount, 1000)
        self.assertTrue(note.cashed_date)
        notification = note.message_ids.filtered(lambda message: "BO - the last" in (message.subject or ""))
        self.assertEqual(len(notification), 1)
        self.assertNotIn("1000.0", notification.body)

    def test_cashed_keeps_given_cashed_amount(self):
        note = self._new_note("customer", self.partner_a)
        note.cashed_amount = 900
        note.action_cashed()
        self.assertEqual(note.cashed_amount, 900)

    def test_back_to_not_cashed_clears_cashing_data(self):
        note = self._new_note("customer", self.partner_a)
        note.write({"state": "cashed", "cashed_amount": 900, "cashed_date": "2020-03-18"})
        note.action_not_cashed()
        self.assertEqual(note.state, "not_cashed")
        self.assertFalse(note.cashed_amount)
        self.assertFalse(note.cashed_date)

    def test_reports_print_the_notes(self):
        """The bill and the inventory print the data of the selected notes."""
        notes = self._new_note("customer", self.partner_a) | self._new_note("vendor", self.partner_b)
        for report_name in ("report_promissory_note", "report_promissory_note_content"):
            html = self.env["ir.actions.report"]._render_qweb_html(
                f"deltatech_promissory_note.{report_name}", notes.ids
            )[0]
            for text in (b"TestA", b"TestB", b"1,000.00"):
                self.assertIn(text, html, report_name)

    def test_search_default_filter_exists(self):
        """The filter set by default by the menu action is defined in the search view."""
        arch = self.env["promissory.note"].get_view(
            self.env.ref("deltatech_promissory_note.view_promissory_note_filter").id, "search"
        )["arch"]
        self.assertIn('name="not_cashed"', arch)


@tagged("post_install", "-at_install", "promissory")
class TestPromissoryNoteCompany(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "Promissory company B"})
        cls.partner = cls.env["res.partner"].create({"name": "Promissory customer"})
        groups = "base.group_user,deltatech_promissory_note.bo_notifications"
        cls.user_a = new_test_user(
            cls.env,
            login="promissory_user_a",
            groups=groups,
            company_id=cls.company_a.id,
            company_ids=[Command.set(cls.company_a.ids)],
        )
        cls.user_b = new_test_user(
            cls.env,
            login="promissory_user_b",
            groups=groups,
            company_id=cls.company_b.id,
            company_ids=[Command.set(cls.company_b.ids)],
        )

    def _create_note(self, user, **values):
        return (
            self.env["promissory.note"]
            .with_user(user)
            .create(
                {
                    "name": "BO company",
                    "date_due": "2020-03-18",
                    "issuer_id": self.partner.id,
                    "beneficiary_id": user.company_id.partner_id.id,
                    "amount": 1000,
                    "currency_id": self.env.ref("base.EUR").id,
                    "is_last_bo": True,
                    **values,
                }
            )
        )

    def test_notes_of_other_company_not_accessible(self):
        note_a = self._create_note(self.user_a)
        note_b = self._create_note(self.user_b)
        found = self.env["promissory.note"].with_user(self.user_a).search([])
        self.assertIn(note_a, found)
        self.assertNotIn(note_b, found)
        other = note_b.with_user(self.user_a)
        other.invalidate_recordset()
        with self.assertRaises(AccessError):
            other.read(["name"])
        with self.assertRaises(AccessError):
            other.write({"name": "changed"})
        with self.assertRaises(AccessError):
            other.unlink()

    def test_company_of_the_note(self):
        self.assertEqual(self._create_note(self.user_a).company_id, self.company_a)
        self.assertEqual(self._create_note(self.user_b).company_id, self.company_b)
        with self.assertRaises(AccessError):
            self._create_note(self.user_a, company_id=self.company_b.id)

    def test_only_users_of_the_company_are_notified(self):
        note = self._create_note(self.user_a)
        note.action_cashed()
        notification = note.sudo().message_ids.filtered(lambda message: "BO - the last" in (message.subject or ""))
        self.assertEqual(len(notification), 1)
        self.assertIn(self.user_a.partner_id, notification.partner_ids)
        self.assertNotIn(self.user_b.partner_id, notification.partner_ids)
