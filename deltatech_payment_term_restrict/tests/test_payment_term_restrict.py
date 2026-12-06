# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPaymentTermRestrict(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group = cls.env.ref("deltatech_payment_term_restrict.group_payment_term")
        cls.partner = cls.env["res.partner"].create({"name": "Test Partner"})
        cls.term = cls.env.ref("account.account_payment_term_30days")
        base_groups = [
            cls.env.ref("base.group_partner_manager").id,
            cls.env.ref("sales_team.group_sale_salesman_all_leads").id,
            cls.env.ref("account.group_account_invoice").id,
        ]
        cls.user_restricted = cls.env["res.users"].create(
            {
                "name": "Restricted",
                "login": "ptr_restricted",
                "group_ids": [(6, 0, base_groups)],
            }
        )
        cls.user_allowed = cls.env["res.users"].create(
            {
                "name": "Allowed",
                "login": "ptr_allowed",
                "group_ids": [(6, 0, base_groups + [cls.group.id])],
            }
        )

    def _order_form(self, user):
        return Form(self.env["sale.order"].with_user(user))

    def test_sale_order_restricted(self):
        form = self._order_form(self.user_restricted)
        form.partner_id = self.partner
        with self.assertRaises(AssertionError):
            form.payment_term_id = self.term

    def test_sale_order_allowed(self):
        form = self._order_form(self.user_allowed)
        form.partner_id = self.partner
        form.payment_term_id = self.term
        self.assertEqual(form.payment_term_id, self.term)

    def test_invoice_restricted(self):
        form = Form(
            self.env["account.move"].with_user(self.user_restricted).with_context(default_move_type="out_invoice")
        )
        form.partner_id = self.partner
        with self.assertRaises(AssertionError):
            form.invoice_payment_term_id = self.term

    def test_invoice_allowed(self):
        form = Form(self.env["account.move"].with_user(self.user_allowed).with_context(default_move_type="out_invoice"))
        form.partner_id = self.partner
        form.invoice_payment_term_id = self.term
        self.assertEqual(form.invoice_payment_term_id, self.term)

    def test_partner_restricted(self):
        form = Form(self.partner.with_user(self.user_restricted))
        with self.assertRaises(AssertionError):
            form.property_payment_term_id = self.term

    def test_partner_allowed(self):
        form = Form(self.partner.with_user(self.user_allowed))
        form.property_payment_term_id = self.term
        form.save()
        self.assertEqual(self.partner.property_payment_term_id, self.term)
