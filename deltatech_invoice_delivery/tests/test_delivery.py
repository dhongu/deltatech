# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestInvoiceDelivery(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # the cost stays under every tested net price, so that margin checks of other modules
        # (deltatech_sale_margin, deltatech_sale_commission) installed in the same database pass
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.product_a = cls.env["product.product"].create(
            {"name": "Test A", "is_storable": True, "standard_price": 50, "list_price": 150}
        )
        cls.product_b = cls.env["product.product"].create(
            {"name": "Test B", "is_storable": True, "standard_price": 50, "list_price": 150}
        )
        cls.service = cls.env["product.product"].create({"name": "Test Service", "type": "service"})
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.env.company.id)], limit=1)
        cls.stock_location = cls.warehouse.lot_stock_id
        cls.env["stock.quant"]._update_available_quantity(cls.product_a, cls.stock_location, 1000)
        cls.env["stock.quant"]._update_available_quantity(cls.product_b, cls.stock_location, 1000)
        cls.journal = cls.env["account.journal"].search(
            [("type", "=", "sale"), ("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.journal.invoice_delivery = True

    def _create_invoice(self, lines, journal=None, invoice_date=None):
        return self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": (journal or self.journal).id,
                "invoice_date": invoice_date or fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, {"product_id": product.id, "quantity": qty, "price_unit": price, "discount": discount})
                    for product, qty, price, discount in lines
                ],
            }
        )

    def _sale_order(self, invoice):
        return self.env["sale.order"].search([("from_invoice_id", "=", invoice.id)])

    def test_invoice_creates_confirmed_order_and_delivery(self):
        invoice = self._create_invoice([(self.product_a, 5, 150, 10)])
        invoice.action_post()

        self.assertEqual(invoice.state, "posted")
        order = self._sale_order(invoice)
        self.assertEqual(len(order), 1)
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.picking_ids.mapped("state"), ["done"])
        self.assertEqual(order.order_line.qty_delivered, 5)
        self.assertEqual(order.order_line.qty_invoiced, 5)
        self.assertEqual(self.product_a.with_context(location=self.stock_location.id).qty_available, 995)

    def test_discount_and_taxes_reach_the_order(self):
        invoice = self._create_invoice([(self.product_a, 5, 100, 10)])
        invoice.action_post()

        order = self._sale_order(invoice)
        self.assertAlmostEqual(order.order_line.discount, 10)
        self.assertAlmostEqual(order.order_line.price_subtotal, invoice.invoice_line_ids.price_subtotal)
        self.assertEqual(order.order_line.tax_ids, invoice.invoice_line_ids.tax_ids)

    def test_generated_order_keeps_invoice_tax_mode(self):
        """A tax-included invoice must not become an order that taxes the gross price again (#4203)."""
        self.env.company.account_price_include = "tax_excluded"
        tax = self.env["account.tax"].create({"name": "VAT 21 test", "amount": 21, "type_tax_use": "sale"})
        invoice = self._create_invoice([(self.product_a, 1, 121, 0)])
        invoice.write(
            {
                "document_tax_mode": "tax_included",
                "invoice_line_ids": [(1, invoice.invoice_line_ids.id, {"tax_ids": [(6, 0, tax.ids)]})],
            }
        )
        self.assertEqual((invoice.amount_untaxed, invoice.amount_tax, invoice.amount_total), (100, 21, 121))

        invoice.add_to_sale()

        order = self._sale_order(invoice)
        self.assertEqual(order.document_tax_mode, "tax_included")
        self.assertEqual(order.order_line.price_unit, 121)
        self.assertEqual((order.amount_untaxed, order.amount_tax, order.amount_total), (100, 21, 121))

    def test_journal_without_option_keeps_standard_flow(self):
        journal = self.journal.copy({"name": "Sales without delivery", "code": "SNDL", "invoice_delivery": False})
        invoice = self._create_invoice([(self.product_a, 5, 150, 0)], journal=journal)
        invoice.action_post()

        self.assertEqual(invoice.state, "posted")
        self.assertFalse(self._sale_order(invoice))
        self.assertEqual(self.product_a.with_context(location=self.stock_location.id).qty_available, 1000)

    def test_service_lines_are_not_ordered(self):
        invoice = self._create_invoice([(self.product_a, 1, 150, 0), (self.service, 1, 50, 0)])
        invoice.action_post()

        order = self._sale_order(invoice)
        self.assertEqual(order.order_line.product_id, self.product_a)
        service_line = invoice.invoice_line_ids.filtered(lambda line: line.product_id == self.service)
        self.assertFalse(service_line.sale_line_ids)

    def test_not_enough_stock_blocks_posting(self):
        invoice = self._create_invoice([(self.product_a, 5000, 150, 0)])
        with self.assertRaisesRegex(UserError, "available"), self.env.cr.savepoint():
            invoice.action_post()

        self.assertEqual(invoice.state, "draft")
        self.assertFalse(self._sale_order(invoice))

    def test_negative_quantity_returns_to_stock(self):
        invoice = self._create_invoice([(self.product_a, 10, 150, 0), (self.product_b, -10, 150, 0)])
        invoice.action_post()

        self.assertEqual(invoice.state, "posted")
        order = self._sale_order(invoice)
        self.assertTrue(all(state == "done" for state in order.picking_ids.mapped("state")))
        self.assertEqual(self.product_a.with_context(location=self.stock_location.id).qty_available, 990)
        self.assertEqual(self.product_b.with_context(location=self.stock_location.id).qty_available, 1010)

    def test_multi_step_delivery_is_refused(self):
        self.warehouse.delivery_steps = "pick_ship"
        invoice = self._create_invoice([(self.product_a, 1, 150, 0)])
        with self.assertRaisesRegex(UserError, "one step"), self.env.cr.savepoint():
            invoice.action_post()

        self.assertEqual(invoice.state, "draft")

    def test_invoice_form_context_does_not_reach_the_delivery(self):
        # Posted from the invoice form, the context carries default_move_type, also a field of stock.picking
        invoice = self._create_invoice([(self.product_a, 3, 150, 0), (self.product_b, -1, 150, 0)])
        invoice.with_context(default_move_type="out_invoice", default_journal_id=self.journal.id).action_post()

        self.assertEqual(invoice.state, "posted")
        pickings = self._sale_order(invoice).picking_ids
        self.assertTrue(all(state == "done" for state in pickings.mapped("state")))
        self.assertTrue(all(move_type in ("direct", "one") for move_type in pickings.mapped("move_type")))

    def test_native_batch_validation_generates_delivery(self):
        """Native validation paths call _post directly and must generate the delivery too (#3538)."""
        invoice = self._create_invoice([(self.product_a, 4, 150, 0)])
        invoice.action_validate_moves_with_confirmation()

        self.assertEqual(invoice.state, "posted")
        order = self._sale_order(invoice)
        self.assertEqual(len(order), 1)
        self.assertEqual(order.picking_ids.mapped("state"), ["done"])

    def test_direct_post_generates_delivery_once(self):
        invoice = self._create_invoice([(self.product_a, 2, 150, 0)])
        invoice._post(soft=False)
        self.assertEqual(len(self._sale_order(invoice)), 1)
        self.assertEqual(self.product_a.with_context(location=self.stock_location.id).qty_available, 998)

    def test_scheduled_future_invoice_is_not_delivered(self):
        """A soft post (scheduled posting) of a future dated invoice leaves it untouched."""
        invoice = self._create_invoice(
            [(self.product_a, 2, 150, 0)], invoice_date=fields.Date.today() + timedelta(days=10)
        )
        invoice._post(soft=True)
        self.assertEqual(invoice.state, "draft")
        self.assertFalse(self._sale_order(invoice))

    def _foreign_currency_setup(self):
        """A foreign currency worth half of the company currency, and a customer pricelist in the company currency"""
        company_currency = self.env.company.currency_id
        foreign = self.env.ref("base.EUR") if company_currency != self.env.ref("base.EUR") else self.env.ref("base.USD")
        foreign.active = True
        # rate 2: 100 foreign = 50 in the company currency
        self.env["res.currency.rate"].create(
            {"currency_id": foreign.id, "name": fields.Date.today(), "rate": 2.0, "company_id": self.env.company.id}
        )
        company_pricelist = self.env["product.pricelist"].create(
            {"name": "Company currency", "currency_id": company_currency.id, "company_id": self.env.company.id}
        )
        self.partner.with_company(self.env.company).property_product_pricelist = company_pricelist
        return foreign, company_pricelist

    def _create_foreign_invoice(self, currency):
        return self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": self.journal.id,
                "currency_id": currency.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, {"product_id": self.product_a.id, "quantity": 1, "price_unit": 100, "tax_ids": [(5, 0, 0)]})
                ],
            }
        )

    def test_foreign_invoice_takes_pricelist_in_its_currency(self):
        """The order takes a pricelist in the invoice currency, not the customer's one in another currency (#4204)."""
        foreign, _company_pricelist = self._foreign_currency_setup()
        foreign_pricelist = self.env["product.pricelist"].create(
            {"name": "Foreign currency", "currency_id": foreign.id, "company_id": self.env.company.id}
        )
        invoice = self._create_foreign_invoice(foreign)
        invoice.add_to_sale()
        self.env.invalidate_all()

        order = self._sale_order(invoice)
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.pricelist_id, foreign_pricelist)
        self.assertEqual(order.currency_id, foreign)
        self.assertAlmostEqual(order.amount_untaxed, 100)

    def test_foreign_invoice_without_pricelist_converts_prices(self):
        """Without a pricelist in the invoice currency, 100 foreign must not become 100 in the company currency.

        In 20.0 the order currency comes only from the pricelist, so the order is in the company currency
        and the prices are converted at the invoice date: 100 foreign = 50.
        """
        foreign, _company_pricelist = self._foreign_currency_setup()
        self.env["product.pricelist"].search([("currency_id", "=", foreign.id)]).action_archive()
        invoice = self._create_foreign_invoice(foreign)
        invoice.add_to_sale()
        self.env.invalidate_all()

        order = self._sale_order(invoice)
        self.assertEqual(order.state, "sale")
        self.assertFalse(order.pricelist_id)
        self.assertEqual(order.currency_id, self.env.company.currency_id)
        self.assertAlmostEqual(order.amount_untaxed, 50)

    def test_order_in_other_currency_gets_converted_price(self):
        """When the order is in another currency than the invoice, the price is converted at the invoice date."""
        foreign, company_pricelist = self._foreign_currency_setup()
        invoice = self._create_foreign_invoice(foreign)
        order = self.env["sale.order"].create(
            {"partner_id": self.partner.id, "pricelist_id": company_pricelist.id, "company_id": self.env.company.id}
        )
        self.assertEqual(order.currency_id, self.env.company.currency_id)

        vals = invoice._prepare_sale_order_line_from_invoice_line(invoice.invoice_line_ids, order)
        self.assertAlmostEqual(vals["price_unit"], 50)

    def _analytic_account(self, applicability):
        plan = self.env["account.analytic.plan"].create(
            {"name": "Test Plan 4205", "default_applicability": applicability}
        )
        return self.env["account.analytic.account"].create({"name": "Test Analytic 4205", "plan_id": plan.id})

    def _create_invoice_with_analytic(self, analytic_account):
        invoice = self._create_invoice([(self.product_a, 3, 150, 0)])
        invoice.invoice_line_ids.analytic_distribution = {str(analytic_account.id): 100.0}
        return invoice

    def test_analytic_distribution_reaches_the_order(self):
        """The generated order line keeps the analytic distribution of the invoice line (#4205)."""
        analytic_account = self._analytic_account("optional")
        invoice = self._create_invoice_with_analytic(analytic_account)
        invoice.action_post()

        self.assertEqual(invoice.state, "posted")
        order_line = self._sale_order(invoice).order_line
        self.assertEqual(order_line.analytic_distribution, {str(analytic_account.id): 100.0})
        self.assertEqual(order_line.analytic_distribution, invoice.invoice_line_ids.analytic_distribution)

    def test_mandatory_analytic_plan_does_not_block_posting(self):
        """With a mandatory plan the order confirmation accepts the distribution copied from the invoice (#4205)."""
        analytic_account = self._analytic_account("mandatory")
        invoice = self._create_invoice_with_analytic(analytic_account)
        invoice.with_context(validate_analytic=True).action_post()

        self.assertEqual(invoice.state, "posted")
        order = self._sale_order(invoice)
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.order_line.analytic_distribution, {str(analytic_account.id): 100.0})
