# ©  2015-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo.exceptions import ValidationError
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
        self.bank = self.env["res.bank"].create({"name": "TEST Bank", "bic": "TESTROBU"})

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
        promissory_note.bank_issuer_id = self.bank
        promissory_note.bank_beneficiary_id = self.bank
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
            self.assertEqual(messages.partner_ids, notified.partner_id)

    def test_cashed_fills_amount_and_date_and_posts_once(self):
        """Set cashed fills the cashed data and posts a single notification, even with several recipients."""
        users = [
            new_test_user(
                self.env, login=f"test_bo_n{i}", groups="base.group_user,deltatech_promissory_note.bo_notifications"
            )
            for i in range(2)
        ]
        note = self._new_note("customer", self.partner_a)
        note.action_cashed()
        self.assertEqual(note.cashed_amount, 1000)
        self.assertTrue(note.cashed_date)
        notification = note.message_ids.filtered(lambda message: "BO - the last" in (message.subject or ""))
        self.assertEqual(len(notification), 1)
        for user in users:
            self.assertIn(user.partner_id, notification.partner_ids)
        self.assertNotIn("1000.0", notification.body)

    def test_cashed_keeps_given_cashed_amount(self):
        note = self._new_note("customer", self.partner_a)
        note.cashed_amount = 900
        note.action_cashed()
        self.assertEqual(note.cashed_amount, 900)

    def test_cancelled_back_to_not_cashed(self):
        note = self._new_note("customer", self.partner_a)
        note.action_cancel()
        note.action_not_cashed()
        self.assertEqual(note.state, "not_cashed")
        self.assertFalse(note.cashed_date)

    def test_onchange_beneficiary_fills_bank(self):
        """Choosing the beneficiary fills its bank data; clearing it clears them."""
        partner_bank = self.env["res.partner.bank"].create(
            {"partner_id": self.partner_b.id, "acc_number": "RO49AAAA1B31007593840000", "bank_id": self.bank.id}
        )
        form = Form(self.env["promissory.note"])
        form.type = "customer"
        form.beneficiary_id = self.partner_b
        self.assertEqual(form.acc_beneficiary, partner_bank.acc_number)
        self.assertEqual(form.bank_beneficiary_id, self.bank)
        form.beneficiary_id = self.partner_a
        self.assertFalse(form.acc_beneficiary)
        self.assertFalse(form.bank_beneficiary_id)

    def test_search_view_has_not_cashed_filter(self):
        """The action default filter exists in the search view."""
        view = self.env["promissory.note"].get_views([(False, "search")])["views"]["search"]
        self.assertIn('name="not_cashed"', view["arch"])
        self.assertIn(
            "search_default_not_cashed", self.env.ref("deltatech_promissory_note.action_promissory_note").context
        )

    def test_reports_are_not_empty(self):
        notes = self._new_note("customer", self.partner_a) | self._new_note("vendor", self.partner_b)
        for xmlid in ("action_report_promissory_note", "action_report_promissory_note_content"):
            report = self.env.ref(f"deltatech_promissory_note.{xmlid}")
            html = report._render_qweb_html(report.report_name, notes.ids)[0].decode()
            self.assertIn("TestA", html)
            self.assertIn("TestB", html)
            self.assertIn("1,000.00", html)

    def test_company_default(self):
        self.assertEqual(self._new_note("customer", self.partner_a).company_id, self.env.company)
