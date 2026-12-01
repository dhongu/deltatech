# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    # not payment_date: since Odoo 19 account.move.line already has payment_date ("Next Payment Date")
    full_payment_date = fields.Date(string="Payment Date", compute="_compute_payment_days", store=True)
    payment_days = fields.Integer(string="Payment Days", compute="_compute_payment_days", store=True)
    payment_days_simple = fields.Float(string="Plain payment days", compute="_compute_payment_days_simple", store=True)

    @api.depends("date", "full_reconcile_id")
    def _compute_payment_days(self):
        for aml in self:
            payment_date = False
            if aml.full_reconcile_id and aml.journal_id.type in ["sale", "purchase", "sale_refund", "purchase_refund"]:
                if aml.debit > 0:
                    for line in aml.full_reconcile_id.reconciled_line_ids:
                        if line.credit > 0:
                            payment_date = line.date
                            break
                if aml.credit > 0:
                    for line in aml.full_reconcile_id.reconciled_line_ids:
                        if line.debit > 0:
                            payment_date = line.date
                            break
            # always assign: a line that is no longer fully reconciled loses its payment date and days
            aml.full_payment_date = payment_date
            aml.payment_days = (payment_date - aml.date).days if payment_date and aml.date else 0

    @api.depends("date", "full_reconcile_id", "move_id.payment_state")
    def _compute_payment_days_simple(self):
        for aml in self:
            try:
                if aml.full_reconcile_id:
                    if aml.move_id.move_type in ["out_invoice", "in_invoice"] and aml.parent_state == "posted":
                        payment_date = False
                        if aml.debit > 0:
                            for line in aml.full_reconcile_id.reconciled_line_ids:
                                if line.credit > 0:
                                    payment_date = line.date
                                    break
                        if aml.credit > 0:
                            for line in aml.full_reconcile_id.reconciled_line_ids:
                                if line.debit > 0:
                                    payment_date = line.date
                                    break
                        if payment_date:
                            diff = payment_date - aml.date
                            aml.payment_days_simple = diff.days
            except Exception as e:
                _logger.info(f"Compute payment days failed for id {aml.move_id.id}: {e}")
