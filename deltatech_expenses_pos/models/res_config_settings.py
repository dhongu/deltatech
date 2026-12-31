# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    pos_expenses_cash_out = fields.Boolean(related="pos_config_id.expenses_cash_out", readonly=False)
    pos_expenses_cash_out_advance = fields.Boolean(related="pos_config_id.expenses_cash_out_advance", readonly=False)
    pos_expenses_cash_out_limit = fields.Monetary(related="pos_config_id.expenses_cash_out_limit", readonly=False)
    pos_expenses_document_required = fields.Boolean(related="pos_config_id.expenses_document_required", readonly=False)
    pos_expenses_category_ids = fields.Many2many(related="pos_config_id.expenses_category_ids", readonly=False)
    pos_expenses_journal_id = fields.Many2one(related="pos_config_id.expenses_journal_id", readonly=False)
    pos_expenses_settlement_journal_id = fields.Many2one(
        related="pos_config_id.expenses_settlement_journal_id", readonly=False
    )
