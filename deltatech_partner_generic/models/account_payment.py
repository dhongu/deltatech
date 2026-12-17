# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, models


class AccountPayment(models.Model):
    _inherit = "account.payment"

    @api.depends("payment_type", "partner_id.commercial_partner_id", "company_id.generic_partner_id")
    def _compute_available_journal_ids(self):
        res = super()._compute_available_journal_ids()
        for payment in self:
            generic_partner = payment.company_id.generic_partner_id
            if generic_partner and payment.partner_id.commercial_partner_id == generic_partner:
                payment.available_journal_ids = payment.available_journal_ids.filtered(
                    lambda journal: not journal.restriction and journal.type in ("bank", "cash")
                )
        return res

    @api.depends("company_id", "partner_id")
    def _compute_journal_id(self):
        res = super()._compute_journal_id()
        for payment in self:
            generic_partner = payment.company_id.generic_partner_id
            if not generic_partner or payment.partner_id.commercial_partner_id != generic_partner:
                continue
            allowed = payment.available_journal_ids._origin
            if payment.journal_id._origin not in allowed:
                payment.journal_id = allowed[:1]
        return res
