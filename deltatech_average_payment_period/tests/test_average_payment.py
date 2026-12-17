# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields
from odoo.tests import common, tagged


@tagged("post_install", "-at_install")
class TestAveragePaymentPeriod(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Partner"})
        cls.journal_sale = cls.env["account.journal"].search([("type", "=", "sale")], limit=1)
        cls.journal_bank = cls.env["account.journal"].search([("type", "=", "bank")], limit=1)

    def test_average_payment_period(self):
        # 1. Creează o factură de vânzare (out_invoice)
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": self.journal_sale.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Test product",
                            "quantity": 1,
                            "price_unit": 100.0,
                        },
                    )
                ],
            }
        )
        invoice.action_post()

        # 2. Înregistrează o plată pentru această factură peste 10 zile
        payment_date = fields.Date.add(invoice.invoice_date, days=10)

        # Obține liniile de plată ce pot fi reconciliate
        receivable_line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == "asset_receivable")

        # Creează plata folosind account.payment.register pentru simplitate și reconciliere automată
        payment_register = (
            self.env["account.payment.register"]
            .with_context(active_model="account.move", active_ids=invoice.ids)
            .create(
                {
                    "journal_id": self.journal_bank.id,
                    "payment_date": payment_date,
                    "amount": invoice.amount_total,
                }
            )
        )
        payment_register.action_create_payments()

        # Verifică dacă factura este plătită și reconciliată
        self.assertEqual(invoice.payment_state, "paid", "Factura ar trebui să fie în starea 'paid'")

        # 3. Verifică calculul payment_days pe liniile facturii
        # Forțăm recalcularea câmpurilor compute store=True dacă e cazul,
        # deși în Odoo 17+ se face automat la flush.
        invoice.invalidate_model(["line_ids"])
        receivable_line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == "asset_receivable")

        # read from the database, not from the cache filled by the compute
        receivable_line.invalidate_recordset()
        for line in receivable_line:
            self.assertTrue(line.full_reconcile_id, "Linia ar trebui să fie reconciliată complet")
            self.assertEqual(
                line.full_payment_date, payment_date, "Data plății ar trebui să fie data plății înregistrate"
            )
            self.assertEqual(line.payment_days, 10, "Zilele de plată ar trebui să fie 10")
            self.assertEqual(line.payment_days_simple, 10.0, "Zilele de plată simple ar trebui să fie 10.0")

    def test_report_average_payment(self):
        # Verificăm că raportul (view-ul SQL) poate fi citit fără erori
        self.test_average_payment_period()
        self.env.flush_all()

        report_lines = self.env["account.average.payment.report"].search([("partner_id", "=", self.partner.id)])
        self.assertTrue(
            len(report_lines) > 0, "Raportul ar trebui să conțină cel puțin o linie pentru partenerul de test"
        )

        # Verificăm datele din raport
        for line in report_lines:
            self.assertEqual(line.payment_days, 10, "Zilele de plată în raport ar trebui să fie 10")

        # Verificăm _read_group-ul customizat
        group_data = self.env["account.average.payment.report"]._read_group(
            [("partner_id", "=", self.partner.id)], ["partner_id"], ["payment_days:avg"]
        )
        self.assertEqual(group_data[0][1], 10.0, "Media zilelor de plată în raport ar trebui să fie 10.0")

    def _paid_invoice(self, amount, days):
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": self.journal_sale.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, {"name": "Test product", "quantity": 1, "price_unit": amount, "tax_ids": []})
                ],
            }
        )
        invoice.action_post()
        self.env["account.payment.register"].with_context(active_model="account.move", active_ids=invoice.ids).create(
            {"journal_id": self.journal_bank.id, "payment_date": fields.Date.add(invoice.invoice_date, days=days)}
        )._create_payments()
        return invoice

    def test_pivot_weighted_average(self):
        """The pivot (grouping sets) weights Payment Days by amount, like the graph (_read_group)."""
        self._paid_invoice(10000.0, 10)
        self._paid_invoice(1000.0, 40)
        self.env.flush_all()
        report = self.env["account.average.payment.report"]
        domain = [("partner_id", "=", self.partner.id)]
        expected = (10000.0 * 10 + 1000.0 * 40) / 11000.0  # 12,73 zile, nu media simplă de 25
        total, by_partner = report._read_grouping_sets(
            domain, [[], ["partner_id"]], ["payment_days:avg", "payment_days_simple:avg", "__count"]
        )
        self.assertAlmostEqual(total[0][0], expected, places=2)
        self.assertAlmostEqual(total[0][1], 25.0, places=2)
        self.assertEqual(total[0][2], 2)
        self.assertEqual(by_partner[0][0], self.partner)
        self.assertAlmostEqual(by_partner[0][1], expected, places=2)
        # the webclient entry point of the pivot view
        groups = report.formatted_read_grouping_sets(domain, [["partner_id"]], ["payment_days:avg"])
        self.assertAlmostEqual(groups[0][0]["payment_days:avg"], expected, places=2)
        # the graph view
        rows = report._read_group(domain, ["partner_id"], ["payment_days:avg"])
        self.assertAlmostEqual(rows[0][1], expected, places=2)

    def test_unreconcile_resets_payment_days(self):
        """Undoing the reconciliation clears the stored payment date and days of the line."""
        invoice = self._paid_invoice(500.0, 7)
        self.env.flush_all()
        line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == "asset_receivable")
        line.invalidate_recordset()
        self.assertEqual(line.payment_days, 7)
        line.remove_move_reconcile()
        self.env.flush_all()
        line.invalidate_recordset()
        self.assertFalse(line.full_reconcile_id)
        self.assertFalse(line.full_payment_date)
        self.assertEqual(line.payment_days, 0)

    def test_manual_reconcile_sets_payment_days(self):
        """A reconciliation made from the lines (not from a payment) also fills the payment days."""
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": self.journal_sale.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, {"name": "Test product", "quantity": 1, "price_unit": 300.0, "tax_ids": []})
                ],
            }
        )
        invoice.action_post()
        inv_line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == "asset_receivable")
        entry = self.env["account.move"].create(
            {
                "move_type": "entry",
                "date": fields.Date.add(invoice.date, days=12),
                "journal_id": self.journal_bank.id,
                "line_ids": [
                    (
                        0,
                        0,
                        {"account_id": inv_line.account_id.id, "partner_id": self.partner.id, "credit": inv_line.debit},
                    ),
                    (
                        0,
                        0,
                        {
                            "account_id": self.journal_bank.default_account_id.id,
                            "partner_id": self.partner.id,
                            "debit": inv_line.debit,
                        },
                    ),
                ],
            }
        )
        entry.action_post()
        (inv_line + entry.line_ids.filtered(lambda l: l.account_id == inv_line.account_id)).reconcile()
        self.env.flush_all()
        inv_line.invalidate_recordset()
        self.assertTrue(inv_line.full_reconcile_id)
        self.assertEqual(inv_line.full_payment_date, entry.date)
        self.assertEqual(inv_line.payment_days, 12)

    def test_unreconcile_resets_plain_payment_days(self):
        """AVGPAY-001: undoing the reconciliation also clears Plain payment days."""
        invoice = self._paid_invoice(500.0, 7)
        self.env.flush_all()
        line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == "asset_receivable")
        line.invalidate_recordset()
        self.assertEqual(line.payment_days_simple, 7.0)
        line.remove_move_reconcile()
        self.env.flush_all()
        line.invalidate_recordset()
        self.assertEqual(line.payment_days_simple, 0.0)

    def test_instalments_keep_latest_payment_date(self):
        """An invoice paid in instalments keeps the date of the payment that closes it."""
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": self.journal_sale.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, {"name": "Test product", "quantity": 1, "price_unit": 300.0, "tax_ids": []})
                ],
            }
        )
        invoice.action_post()
        for amount, days in ((100.0, 5), (200.0, 12)):
            self.env["account.payment.register"].with_context(
                active_model="account.move", active_ids=invoice.ids
            ).create(
                {
                    "journal_id": self.journal_bank.id,
                    "amount": amount,
                    "payment_date": fields.Date.add(invoice.invoice_date, days=days),
                }
            )._create_payments()
        self.env.flush_all()
        line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == "asset_receivable")
        line.invalidate_recordset()
        self.assertTrue(line.full_reconcile_id)
        self.assertEqual(line.full_payment_date, fields.Date.add(invoice.invoice_date, days=12))
        self.assertEqual(line.payment_days, 12)
