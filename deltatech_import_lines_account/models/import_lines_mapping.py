# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, fields, models

# document types of the accounting import, stored in the res_model of the saved mappings
IMPORT_TYPES = [
    ("import.account.entry", "Journal Entries (import)"),
    ("import.account.invoice", "Invoices (import)"),
    ("import.account.opening", "Opening Balances (import)"),
]

# column targets added by the accounting import; product, quantity, price_unit, discount and
# description are the targets of deltatech_import_lines
ACCOUNT_TARGETS = [
    ("ref", "Number"),
    ("date", "Date"),
    ("journal", "Journal"),
    ("move_type", "Document Type"),
    ("invoice_date", "Invoice Date"),
    ("partner", "Partner"),
    ("account", "Account"),
    ("label", "Label"),
    ("debit", "Debit"),
    ("credit", "Credit"),
    ("amount", "Amount"),
    ("currency", "Currency"),
    ("amount_currency", "Amount in Currency"),
    ("date_maturity", "Due Date"),
    ("analytic", "Analytic"),
    ("tax", "Taxes"),
    ("payment_amount", "Payment Amount"),
    ("payment_date", "Payment Date"),
    ("payment_journal", "Payment Journal"),
]


class ImportLinesMapping(models.Model):
    _inherit = "import.lines.mapping"

    @api.model
    def _selection_res_model(self):
        return super()._selection_res_model() + IMPORT_TYPES


class ImportLinesMappingColumn(models.Model):
    _inherit = "import.lines.mapping.column"

    target = fields.Selection(selection_add=ACCOUNT_TARGETS, ondelete={key: "cascade" for key, __ in ACCOUNT_TARGETS})
