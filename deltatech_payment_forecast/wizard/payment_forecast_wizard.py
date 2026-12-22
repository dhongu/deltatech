# Copyright (c) 2024-now Terrabit Solutions All Rights Reserved


from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.tools import SQL


class PaymentForecastWizard(models.TransientModel):
    _name = "payment.forecast.wizard"
    _description = "Payment forecast wizard"

    date_to = fields.Date(string="End Date", required=True, default=fields.Date.today)
    company_id = fields.Many2one("res.company", "Company", required=True, default=lambda self: self.env.company)

    def get_estimated_payment_date(self, invoice):
        """
        Computes average payment time for invoice's commercial partner
        :param invoice: invoice
        :return: estimated payment date
        """
        # get average payment time
        date_today = fields.Date.context_today(self)
        date_from = date_today - relativedelta(days=365)
        domain = [
            ("partner_id", "=", invoice.commercial_partner_id.id),
            ("date", ">=", date_from),
            ("move_id.company_id", "=", invoice.company_id.id),
        ]
        # receivable / payable by account type, so any chart of accounts has a payment history
        if invoice.move_type in ["out_invoice", "out_refund"]:
            domain.append(("account_id.account_type", "=", "asset_receivable"))
        else:
            domain.append(("account_id.account_type", "=", "liability_payable"))
        report = self.env["account.average.payment.report"].with_company(invoice.company_id).sudo()
        # the report aggregates payment_days weighted by amount: sum(amount x days) / sum(amount)
        [(average_days,)] = report._read_group(domain, aggregates=["payment_days:avg"])
        partner_payment_days = round(average_days or 0)
        if not partner_payment_days:
            return False
        return invoice.date + relativedelta(days=partner_payment_days)

    def get_forecast_lines(self):
        if self.date_to:
            date_to = self.date_to
        else:
            date_to = fields.Date.today()
        is_cron = self.env.context.get("days_string", False)
        if is_cron:
            days = is_cron
        else:
            days = "Custom"
            self._delete_forecast(days)
        domain = [
            ("company_id", "=", self.company_id.id),
            ("state", "=", "posted"),
            ("move_type", "in", ["out_invoice", "out_refund", "in_invoice", "in_refund"]),
            ("invoice_date_due", "<=", date_to),
            ("payment_state", "in", ["not_paid", "partial"]),
        ]
        invoices = self.env["account.move"].search(domain)
        lines = []
        for invoice in invoices:
            if invoice.move_type in ["out_invoice", "out_refund"]:
                move_type = "outgoing"
            else:
                move_type = "incoming"
            estimated_payment_date = self.get_estimated_payment_date(invoice)
            if not estimated_payment_date:
                payment_amount_forecasted = invoice.amount_residual_signed
            else:
                if estimated_payment_date <= self.date_to:
                    payment_amount_forecasted = invoice.amount_residual_signed
                else:
                    payment_amount_forecasted = 0.0
            vals = {
                "partner_id": invoice.commercial_partner_id.id,
                "move_id": invoice.id,
                # signed amounts are expressed in company currency
                "currency_id": invoice.company_currency_id.id,
                "move_date": invoice.date,
                "move_due_date": invoice.invoice_date_due,
                "move_amount": invoice.amount_total_signed,
                "journal_id": invoice.journal_id.id,
                "move_type": move_type,
                "move_amount_residual": invoice.amount_residual_signed,
                "payment_amount_forecasted": payment_amount_forecasted,
                "days": days,
                "company_id": self.company_id.id,
            }
            lines.append(vals)
        self.env["payment.forecast"].sudo().create(lines)
        if is_cron:
            return True
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "deltatech_payment_forecast.action_payment_forecats_report"
        )
        action["context"] = {"search_default_days_custom": 1}
        return action

    def _delete_forecast(self, days):
        """Replace only the snapshot of the wizard company for the given day bucket"""
        self.env.cr.execute(
            SQL("DELETE FROM payment_forecast WHERE days = %s AND company_id = %s", days, self.company_id.id)
        )

    @api.model
    def get_forecast_cron(self, days=0):
        if days:
            date_to = fields.Date.today() + relativedelta(days=days)
            days_string = str(days)
            # the scheduled action runs as OdooBot, who is not a member of every company
            companies = self.env.user.company_ids
            if self.env.su:
                companies = self.env["res.company"].search([])  # pylint: disable=no-search-all
            for company in companies:
                wizard = self.with_company(company).create({"date_to": date_to, "company_id": company.id})
                wizard._delete_forecast(days_string)
                wizard.with_context(days_string=days_string).get_forecast_lines()
