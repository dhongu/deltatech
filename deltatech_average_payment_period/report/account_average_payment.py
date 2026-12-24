# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models, tools
from odoo.tools import SQL


class AccountAveragePaymentReport(models.Model):
    _name = "account.average.payment.report"
    _description = "Average Payment Period"
    _auto = False
    _rec_name = "date"

    partner_id = fields.Many2one("res.partner", string="Partner", readonly=True)
    date = fields.Date(string="Date")
    payment_date = fields.Date(string="Payment Date", readonly=True)
    payment_days = fields.Integer(string="Payment Days", readonly=True, aggregator="avg")
    # period_id = fields.Many2one('account.period', string="Period", readonly=True)
    journal_id = fields.Many2one("account.journal", string="Journal", readonly=True)
    move_id = fields.Many2one("account.move", string="Account Move", readonly=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True)
    ref = fields.Char("Reference", readonly=True)
    # invoice_id = fields.Many2one('account.invoice',string="Invoice",readonly=True)
    account_code = fields.Char(string="Account Code", related="account_id.code", readonly=True)
    account_id = fields.Many2one("account.account", string="Account", readonly=True)
    debit = fields.Float("Debit", readonly=True)
    credit = fields.Float("Credit", readonly=True)
    balance = fields.Float("Balance", readonly=True)
    weight = fields.Float("Weight", readonly=True)
    amount = fields.Float("Amount", readonly=True)
    payment_days_simple = fields.Float("Plain payment days", readonly=True, aggregator="avg")

    @api.model
    def _weighted_days_aggregates(self, aggregates):
        """Aggregates to read for an amount-weighted Payment Days: (payment_days specs, new list)."""
        payment_days_aggs = [agg for agg in aggregates if agg.split(":")[0] == "payment_days"]
        new_aggregates = list(aggregates)
        if payment_days_aggs:
            for extra in ("weight:sum", "amount:sum"):
                if extra not in new_aggregates:
                    new_aggregates.append(extra)
        return payment_days_aggs, new_aggregates

    @api.model
    def _apply_weighted_days(self, rows, groupby_count, aggregates, new_aggregates, payment_days_aggs):
        """Replace Payment Days in each row by sum(amount x days) / sum(amount) and drop the extra aggregates."""
        days_idx = [groupby_count + i for i, agg in enumerate(aggregates) if agg in payment_days_aggs]
        weight_idx = groupby_count + new_aggregates.index("weight:sum")
        amount_idx = groupby_count + new_aggregates.index("amount:sum")
        result = []
        for row in rows:
            row_list = list(row)
            amount = row_list[amount_idx] or 0.0
            days = abs((row_list[weight_idx] or 0.0) / amount) if amount else 0.0
            for idx in days_idx:
                row_list[idx] = days
            result.append(tuple(row_list[: groupby_count + len(aggregates)]))
        return result

    @api.model
    def _read_group(
        self,
        domain: list,
        groupby: list[str] = (),
        aggregates: list[str] = (),
        having: list = (),
        offset: int = 0,
        limit: int | None = None,
        order: str | None = None,
    ) -> list[tuple]:
        # list and graph views
        payment_days_aggs, new_aggregates = self._weighted_days_aggregates(aggregates)
        res = super()._read_group(domain, groupby, new_aggregates, having, offset, limit, order)
        if not payment_days_aggs:
            return res
        return self._apply_weighted_days(res, len(groupby), aggregates, new_aggregates, payment_days_aggs)

    @api.model
    def _read_grouping_sets(self, domain, grouping_sets, aggregates=(), order=None):
        # pivot view: it reads all its groupings at once and does not go through _read_group
        payment_days_aggs, new_aggregates = self._weighted_days_aggregates(aggregates)
        res = super()._read_grouping_sets(domain, grouping_sets, new_aggregates, order)
        if not payment_days_aggs:
            return res
        return [
            self._apply_weighted_days(rows, len(groupby), aggregates, new_aggregates, payment_days_aggs)
            for groupby, rows in zip(grouping_sets, res, strict=True)
        ]

    def _select(self):
        sql = """
         select l.id,
            l.partner_id,
            l.date,
            l.full_payment_date as payment_date,
            l.payment_days,

            l.journal_id,
            l.move_id,
            l.company_id,
            l.debit as debit,
            l.credit as credit,
            am.ref as ref,
            l.account_id as account_id,

            abs(coalesce(l.debit, 0.0) - coalesce(l.credit, 0.0)) * l.payment_days as weight,
            abs(coalesce(l.debit, 0.0) - coalesce(l.credit, 0.0))  as amount,
            coalesce(l.debit, 0.0) - coalesce(l.credit, 0.0) as balance,
            l.payment_days_simple as payment_days_simple

        """
        return sql

    def _from(self):
        sql = """
                from    account_move_line l
                left join account_move am on (am.id=l.move_id)
                left join account_journal j on (j.id = l.journal_id)
                left join account_account a on (a.id = l.account_id)
                where am.state = 'posted' and  l.full_reconcile_id is not null and
                      j.type in ('sale', 'purchase', 'sale_refund', 'purchase_refund')

        """
        return sql

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            SQL(
                "CREATE or REPLACE VIEW %s as (%s %s)",
                SQL.identifier(self._table),
                SQL(self._select()),
                SQL(self._from()),
            )
        )
