# Copyright (c) 2026-now Terrabit Solutions All Rights Reserved
# See README.rst file on addons root folder for license details

from odoo import api, models


class AccountFullReconcile(models.Model):
    _inherit = "account.full.reconcile"

    @api.model_create_multi
    def create(self, vals_list):
        # account writes full_reconcile_id on the lines with raw SQL and only invalidates the cache:
        # without modified(), the stored payment date and days of the lines would not be recomputed
        fulls = super().create(vals_list)
        fulls.reconciled_line_ids.modified(["full_reconcile_id"])
        return fulls

    def unlink(self):
        # the lines lose full_reconcile_id through the "set null" of the database foreign key,
        # again without any recompute of the fields that depend on it
        lines = self.reconciled_line_ids
        res = super().unlink()
        lines = lines.exists()
        lines.invalidate_recordset(["full_reconcile_id"])
        lines.modified(["full_reconcile_id"])
        return res
