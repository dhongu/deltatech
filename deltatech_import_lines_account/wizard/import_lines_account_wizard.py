# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import base64
import io
import re
from collections import defaultdict
from datetime import date, datetime

import xlsxwriter

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date, formatLang, html2plaintext

from odoo.addons.deltatech_import_lines.wizard.import_lines_wizard import AmbiguousNumberError, parse_number

from ..models.import_lines_mapping import ACCOUNT_TARGETS

IMPORT_TYPE_SELECTION = [
    ("entry", "Journal Entries"),
    ("invoice", "Invoices"),
    ("opening", "Opening Balances"),
]

# res_model of the saved mappings, per import type
MAPPING_MODELS = {
    "entry": "import.account.entry",
    "invoice": "import.account.invoice",
    "opening": "import.account.opening",
}

LINE_TARGETS = [
    ("product", "Product"),
    ("quantity", "Quantity"),
    ("price_unit", "Unit Price"),
    ("discount", "Discount (%)"),
]

TARGET_SELECTION = ACCOUNT_TARGETS + LINE_TARGETS

TYPE_TARGETS = {
    "entry": [
        "ref",
        "date",
        "journal",
        "partner",
        "account",
        "label",
        "debit",
        "credit",
        "amount",
        "currency",
        "amount_currency",
        "date_maturity",
        "analytic",
        "tax",
    ],
    "invoice": [
        "ref",
        "move_type",
        "invoice_date",
        "date",
        "date_maturity",
        "partner",
        "journal",
        "currency",
        "product",
        "label",
        "account",
        "quantity",
        "price_unit",
        "discount",
        "tax",
        "analytic",
        "payment_amount",
        "payment_date",
        "payment_journal",
    ],
    "opening": [
        "account",
        "partner",
        "label",
        "debit",
        "credit",
        "amount",
        "currency",
        "amount_currency",
        "date_maturity",
    ],
}

# column titles recognised without a saved mapping (lower case); the target label is always recognised
HEADER_GUESS = {
    "ref": ["number", "document", "document number", "numar", "număr", "nr", "nr.", "numar document"]
    + ["număr document", "reference", "ref", "invoice number", "numar factura", "număr factură"],
    "date": ["date", "data", "accounting date", "data contabila", "data contabilă"],
    "journal": ["journal", "jurnal", "journal code", "cod jurnal"],
    "move_type": ["document type", "type", "tip", "tip document"],
    "invoice_date": ["invoice date", "data factura", "data factură", "data facturii"],
    "partner": ["partner", "partener", "customer", "vendor", "client", "furnizor", "cui", "cif", "vat", "tax id"],
    "account": ["account", "cont", "account code", "cod cont", "simbol cont"],
    "label": ["label", "explicatie", "explicație", "explicatii", "explicații", "description", "descriere"]
    + ["name", "denumire"],
    "debit": ["debit", "sold debitor", "sold final debitor", "debit balance", "solduri finale debitoare"],
    "credit": ["credit", "sold creditor", "sold final creditor", "credit balance", "solduri finale creditoare"],
    "amount": ["amount", "balance", "suma", "sumă", "sold"],
    "currency": ["currency", "valuta", "valută", "moneda", "monedă"],
    "amount_currency": ["amount in currency", "suma valuta", "sumă valută", "suma in valuta", "sumă în valută"],
    "date_maturity": ["due date", "scadenta", "scadență", "data scadentei", "data scadenței"],
    "analytic": ["analytic", "analitic", "analytic distribution", "distributie analitica", "distribuție analitică"]
    + ["cost center", "centru de cost"],
    "tax": ["taxes", "tax", "taxe", "taxa", "taxă", "tva", "cota tva", "cotă tva"],
    "product": ["product", "produs", "product code", "cod produs", "internal reference", "sku"],
    "quantity": ["quantity", "qty", "cantitate", "cant", "cant."],
    "price_unit": ["unit price", "price", "pret", "preț", "pret unitar", "preț unitar"],
    "discount": ["discount", "discount (%)", "reducere"],
    "payment_amount": ["payment amount", "paid", "paid amount", "suma platita", "sumă plătită", "incasat"]
    + ["încasat", "platit", "plătit"],
    "payment_date": ["payment date", "data plata", "data plății", "data incasare", "data încasării"],
    "payment_journal": ["payment journal", "jurnal plata", "jurnal plată", "jurnal incasare", "jurnal încasare"],
}

NUMBER_TARGETS = ("debit", "credit", "amount", "amount_currency", "quantity", "price_unit", "discount")
NUMBER_TARGETS += ("payment_amount",)
DATE_TARGETS = ("date", "invoice_date", "date_maturity", "payment_date")

MOVE_TYPE_SELECTION = [
    ("out_invoice", "Customer Invoice"),
    ("in_invoice", "Vendor Bill"),
    ("out_refund", "Customer Credit Note"),
    ("in_refund", "Vendor Credit Note"),
]

# values of the Document Type column (lower case)
MOVE_TYPE_GUESS = {
    "out_invoice": ["out_invoice", "invoice", "customer invoice", "factura", "factură", "factura client"]
    + ["factură client", "fc", "fact. client"],
    "in_invoice": ["in_invoice", "bill", "vendor bill", "factura furnizor", "factură furnizor", "ff"]
    + ["fact. furnizor"],
    "out_refund": ["out_refund", "credit note", "customer credit note", "nota de credit client"]
    + ["notă de credit client", "storno client"],
    "in_refund": ["in_refund", "refund", "vendor credit note", "vendor refund", "nota de credit furnizor"]
    + ["notă de credit furnizor", "storno furnizor"],
}

DATE_FORMATS = ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y.%m.%d", "%Y/%m/%d")

ROW_STATUS = [
    ("ok", "OK"),
    ("error", "Error"),
    ("document", "Document Skipped"),
]

# columns and an example of each template (the titles are the column labels)
TEMPLATES = {
    "entry": [
        ["ref", "date", "journal", "account", "partner", "label", "debit", "credit", "analytic", "tax"],
        ["NC-001", "2026-01-31", "MISC", "641", "", "Salaries January", "10000", "", "ADMIN", ""],
        ["NC-001", "2026-01-31", "MISC", "421", "", "Salaries January", "", "10000", "", ""],
    ],
    "invoice": [
        ["ref", "move_type", "invoice_date", "date_maturity", "partner", "product", "label", "account"]
        + ["quantity", "price_unit", "tax", "payment_amount", "payment_date"],
        ["F-1001", "out_invoice", "2026-01-15", "2026-02-14", "RO1234567", "", "Services", "704"]
        + ["1", "1000", "", "500", "2026-01-20"],
    ],
    "opening": [
        ["account", "partner", "label", "debit", "credit", "date_maturity"],
        ["5121", "", "Bank", "15000", "", ""],
        ["4111", "RO1234567", "Invoice F-0950", "2380", "", "2026-01-15"],
        ["1012", "", "Share capital", "", "17380", ""],
    ],
}


class ImportLinesAccountWizard(models.TransientModel):
    _name = "import.lines.account.wizard"
    _description = "Import Journal Entries and Invoices"
    _check_company_auto = True

    import_type = fields.Selection(IMPORT_TYPE_SELECTION, string="Import", required=True, default="entry")
    state = fields.Selection(
        [("upload", "File"), ("map", "Columns"), ("preview", "Preview")], default="upload", required=True
    )
    company_id = fields.Many2one("res.company", required=True, readonly=True, default=lambda self: self.env.company)
    file = fields.Binary(attachment=False)
    file_name = fields.Char()
    mapping_res_model = fields.Char(compute="_compute_mapping_res_model")
    mapping_id = fields.Many2one(
        "import.lines.mapping", string="Saved Mapping", domain="[('res_model', '=', mapping_res_model)]"
    )
    has_header = fields.Boolean("Header Row", default=True)
    separator = fields.Char(help="Column separator for CSV and TXT files. Leave empty to detect it.")
    journal_id = fields.Many2one(
        "account.journal",
        check_company=True,
        help="Journal of the rows without a Journal column. For invoices, used when its type fits the document.",
    )
    date = fields.Date(help="Date of the opening balance, and of the journal entry rows without a Date column.")
    ref = fields.Char("Reference", help="Reference of the opening balance entry.")
    move_type = fields.Selection(
        MOVE_TYPE_SELECTION,
        string="Default Document Type",
        default="out_invoice",
        help="Type of the invoices without a Document Type column.",
    )
    counterpart_account_id = fields.Many2one(
        "account.account",
        check_company=True,
        help="Account that receives the difference between the debit and the credit balances (e.g. 891). "
        "Without it, an unbalanced file is refused.",
    )
    payment_journal_id = fields.Many2one(
        "account.journal",
        check_company=True,
        domain="[('type', 'in', ('bank', 'cash'))]",
        help="Journal of the payments without a Payment Journal column.",
    )
    post = fields.Boolean("Post Documents", default=True)
    skip_errors = fields.Boolean(
        "Skip Documents With Errors", help="Import the valid documents and skip the documents with an error row."
    )
    column_ids = fields.One2many("import.lines.account.wizard.column", "wizard_id", string="Columns")
    row_ids = fields.One2many("import.lines.account.wizard.row", "wizard_id", string="Rows")
    ok_count = fields.Integer(compute="_compute_counts")
    error_count = fields.Integer(compute="_compute_counts")
    document_count = fields.Integer(compute="_compute_counts")
    mapping_name = fields.Char("Mapping Name")

    @api.depends("import_type")
    def _compute_mapping_res_model(self):
        for wizard in self:
            wizard.mapping_res_model = MAPPING_MODELS[wizard.import_type]

    @api.depends("row_ids.status", "row_ids.doc_key")
    def _compute_counts(self):
        for wizard in self:
            ok_rows = wizard.row_ids.filtered(lambda r: r.status == "ok")
            wizard.ok_count = len(ok_rows)
            wizard.error_count = len(wizard.row_ids) - len(ok_rows)
            wizard.document_count = len(set(ok_rows.mapped("doc_key")))

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        import_type = defaults.get("import_type") or "entry"
        mapping = self.env["import.lines.mapping"]._find_for(MAPPING_MODELS[import_type], False)
        if mapping:
            defaults.update(self._mapping_values(mapping))
        if "journal_id" in fields_list and not defaults.get("journal_id") and import_type != "invoice":
            journal = self.env["account.journal"].search(
                [*self.env["account.journal"]._check_company_domain(self.env.company), ("type", "=", "general")],
                limit=1,
            )
            defaults["journal_id"] = journal.id
        return defaults

    @api.model
    def _mapping_values(self, mapping):
        return {"mapping_id": mapping.id, "has_header": mapping.has_header, "separator": mapping.separator}

    @api.onchange("mapping_id")
    def _onchange_mapping_id(self):
        if self.mapping_id:
            self.update(self._mapping_values(self.mapping_id))

    @api.onchange("import_type")
    def _onchange_import_type(self):
        mapping = self.env["import.lines.mapping"]._find_for(MAPPING_MODELS[self.import_type], False)
        self.mapping_id = mapping

    @api.model
    def _target_label(self, target):
        return dict(self.env["import.lines.account.wizard.column"]._fields["target"]._description_selection(self.env))[
            target
        ]

    def _reopen(self):
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Import from File"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
            "context": dict(self.env.context, dialog_size="extra-large"),
        }

    # ------------------------------------------------------------------
    # Template
    # ------------------------------------------------------------------
    def action_download_template(self):
        self.ensure_one()
        header, *examples = TEMPLATES[self.import_type]
        buffer = io.BytesIO()
        book = xlsxwriter.Workbook(buffer, {"in_memory": True})
        sheet = book.add_worksheet()
        bold = book.add_format({"bold": True})
        for col, target in enumerate(header):
            sheet.write(0, col, self._target_label(target), bold)
            sheet.set_column(col, col, 16)
        for row, values in enumerate(examples, start=1):
            for col, value in enumerate(values):
                if value and header[col] in NUMBER_TARGETS:
                    sheet.write_number(row, col, float(value))
                else:
                    sheet.write_string(row, col, value)
        book.close()
        type_name = dict(IMPORT_TYPE_SELECTION)[self.import_type].lower().replace(" ", "_")
        attachment = self.env["ir.attachment"].create(
            {
                "name": f"import_{type_name}_template.xlsx",
                "datas": base64.b64encode(buffer.getvalue()),
                "res_model": self._name,
                "res_id": self.id,
                "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        )
        return {"type": "ir.actions.act_url", "url": f"/web/content/{attachment.id}?download=true", "target": "self"}

    # ------------------------------------------------------------------
    # File and columns
    # ------------------------------------------------------------------
    def _read_file_rows(self):
        self.ensure_one()
        if not self.file:
            raise UserError(self.env._("Select the file to import."))
        # sudo: the reader of the framework deletes its base_import record, which no group may delete;
        # it only parses the bytes of this file
        reader = self.env["import.lines.wizard"].sudo()
        return reader._read_rows(base64.b64decode(self.file), self.file_name, self.separator)

    def _split_header(self, rows):
        if self.has_header and rows:
            return rows[0], rows[1:]
        return [], rows

    def action_load(self):
        self.ensure_one()
        rows = self._read_file_rows()
        header, data = self._split_header(rows)
        if not data:
            raise UserError(self.env._("The file has no rows to import."))
        width = max(len(row) for row in rows)
        allowed = TYPE_TARGETS[self.import_type]
        columns = []
        used = set()
        for index in range(width):
            title = header[index] if index < len(header) else ""
            sample = next((row[index] for row in data if index < len(row) and row[index]), "")
            target = self._guess_target(index + 1, title)
            # one column per target, the first one wins; only the targets of the import type
            if target in used or target not in allowed:
                target = False
            used.add(target)
            columns.append({"column_index": index + 1, "header": title, "sample": sample[:100], "target": target})
        self.row_ids.unlink()
        self.write({"column_ids": [Command.clear()] + [Command.create(vals) for vals in columns], "state": "map"})
        return self._reopen()

    def _guess_target(self, column_index, title):
        """Target of a file column: from the saved mapping, else from the usual column titles."""
        key = (title or "").strip().casefold()
        mapping = self.mapping_id
        if mapping:
            if key and self.has_header:
                column = mapping.column_ids.filtered(lambda c: (c.header or "").strip().casefold() == key)
                if column:
                    return column[0].target
            column = mapping.column_ids.filtered(lambda c: not c.header and c.column_index == column_index)
            if column:
                return column[0].target
            if mapping.column_ids:
                return False
        if not key:
            return False
        for target in TYPE_TARGETS[self.import_type]:
            if key == self._target_label(target).casefold() or key in HEADER_GUESS.get(target, []):
                return target
        return False

    def _mapped_targets(self):
        """Return {target: column index (0 based)} and check the mapping against the import type."""
        self.ensure_one()
        mapped = {}
        for column in self.column_ids.filtered("target"):
            if column.target in mapped:
                raise UserError(
                    self.env._("The %s target is set on more than one column.", self._target_label(column.target))
                )
            mapped[column.target] = column.column_index - 1
        allowed = TYPE_TARGETS[self.import_type]
        not_allowed = [self._target_label(target) for target in mapped if target not in allowed]
        if not_allowed:
            raise UserError(self.env._("This import does not use the columns: %s.", ", ".join(not_allowed)))
        required = {"entry": ["account"], "invoice": ["ref", "partner", "price_unit"], "opening": ["account"]}
        for target in required[self.import_type]:
            if target not in mapped:
                raise UserError(self.env._("Map a column to %s.", self._target_label(target)))
        if self.import_type != "invoice" and not {"debit", "credit", "amount"} & set(mapped):
            raise UserError(self.env._("Map the Debit and Credit columns or the Amount column."))
        return mapped

    def action_save_mapping(self):
        self.ensure_one()
        self._mapped_targets()
        values = {
            "has_header": self.has_header,
            "separator": self.separator,
            "column_ids": [Command.clear()]
            + [
                Command.create(
                    {
                        "column_index": column.column_index,
                        "header": column.header if self.has_header else False,
                        "target": column.target,
                    }
                )
                for column in self.column_ids.filtered("target")
            ],
        }
        if self.mapping_id and not self.mapping_name:
            self.mapping_id.write(values)
        else:
            values.update(
                {
                    "name": self.mapping_name or dict(IMPORT_TYPE_SELECTION)[self.import_type],
                    "res_model": MAPPING_MODELS[self.import_type],
                }
            )
            self.mapping_id = self.env["import.lines.mapping"].create(values)
        self.mapping_name = False
        return self._reopen()

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------
    @api.model
    def _parse_date(self, value):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        text = str(value or "").strip()
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
        raise ValueError(text)

    def _number_error(self, text, error):
        if isinstance(error, AmbiguousNumberError):
            return self.env._(
                "%s is ambiguous (decimal comma or thousands separator): remove the comma for an integer "
                "or use a decimal point for a decimal number",
                text,
            )
        return self.env._("%s is not a number", text)

    def _read_cells(self, mapped, values):
        """Return the parsed cells of a row and the errors as [(target, message)]."""
        cells = {}
        errors = []
        for target, index in mapped.items():
            text = values[index].strip() if index < len(values) else ""
            if not text:
                continue
            if target in NUMBER_TARGETS:
                try:
                    cells[target] = parse_number(text)
                except ValueError as error:
                    errors.append((target, self._number_error(text, error)))
            elif target in DATE_TARGETS:
                try:
                    cells[target] = self._parse_date(text)
                except ValueError:
                    errors.append((target, self.env._("%s is not a date", text)))
            else:
                cells[target] = text
        return cells, errors

    # --- lookups (one cache per preview) ---
    def _lookup_cache(self):
        company = self.company_id
        Account = self.env["account.account"].with_company(company)
        accounts = defaultdict(lambda: Account)
        for account in Account.search(Account._check_company_domain(company)):
            accounts[account.code.casefold()] |= account
        journals = defaultdict(lambda: self.env["account.journal"])
        for journal in self.env["account.journal"].search(self.env["account.journal"]._check_company_domain(company)):
            journals[journal.code.casefold()] |= journal
            if journal.name.casefold() != journal.code.casefold():
                journals[journal.name.casefold()] |= journal
        taxes = defaultdict(lambda: self.env["account.tax"])
        for tax in self.env["account.tax"].search(self.env["account.tax"]._check_company_domain(company)):
            taxes[tax.name.casefold()] |= tax
            labels = {tax.invoice_label, html2plaintext(tax.description or "").strip()}
            for label in filter(None, labels):
                if label.casefold() != tax.name.casefold():
                    taxes[label.casefold()] |= tax
        currencies = {currency.name.casefold(): currency for currency in self.env["res.currency"].search([])}
        return {
            "accounts": accounts,
            "journals": journals,
            "taxes": taxes,
            "currencies": currencies,
            "partners": {},
            "padded_accounts": {},
            "products": {},
            "analytic": {},
        }

    def _find_account(self, cache, value):
        """Account by code; a shorter code of the previous program (4111) matches the code padded with
        zeros (411100) when only one account has it."""
        key = value.strip().casefold()
        accounts = cache["accounts"].get(key)
        if accounts:
            return accounts
        padded = cache["padded_accounts"]
        if key not in padded:
            Account = self.env["account.account"]
            for code, records in cache["accounts"].items():
                if code.startswith(key) and not code[len(key) :].strip("0"):
                    Account |= records
            padded[key] = Account
        return padded[key]

    def _find_partner(self, cache, value):
        if value in cache["partners"]:
            return cache["partners"][value]
        Partner = self.env["res.partner"].with_context(active_test=False)
        domain = Partner._check_company_domain(self.company_id)
        partners = Partner
        compact = re.sub(r"[\s.\-]", "", value).upper()
        if re.match(r"^(RO)?\d{2,10}$", compact):
            digits = compact.removeprefix("RO")
            partners = Partner.search(domain + [("vat", "in", [digits, "RO" + digits])])
        elif re.match(r"^[A-Z]{2}[0-9A-Z]{2,13}$", compact):
            partners = Partner.search(domain + [("vat", "=", compact)])
        if not partners:
            partners = Partner.search(domain + [("ref", "=", value)])
        if not partners:
            partners = Partner.search(domain + [("name", "=ilike", value)])
        if len(partners) > 1:
            # a company and its contacts share the fiscal code: keep the company
            commercial = partners.commercial_partner_id
            partners = commercial if len(commercial) == 1 else partners.filtered(lambda p: not p.parent_id)
        cache["partners"][value] = partners
        return partners

    def _find_product(self, cache, value):
        if value not in cache["products"]:
            Product = self.env["product.product"]
            domain = Product._check_company_domain(self.company_id)
            products = Product.search(domain + [("default_code", "=", value)], limit=2)
            if not products:
                products = Product.search(domain + [("barcode", "=", value)], limit=2)
            cache["products"][value] = products
        return cache["products"][value]

    def _find_analytic(self, cache, value):
        if value not in cache["analytic"]:
            Analytic = self.env["account.analytic.account"]
            domain = Analytic._check_company_domain(self.company_id)
            accounts = Analytic.search(domain + [("code", "=", value)], limit=2)
            if not accounts:
                accounts = Analytic.search(domain + [("name", "=ilike", value)], limit=2)
            cache["analytic"][value] = accounts
        return cache["analytic"][value]

    def _parse_analytic(self, cache, text):
        """``CODE`` or ``CODE1:60;CODE2:40`` -> analytic distribution, or raise ValueError(message)."""
        distribution = {}
        for part in filter(None, (p.strip() for p in text.split(";"))):
            name, __, percent = part.rpartition(":")
            if not name:
                name, percent = percent, "100"
            try:
                percent = parse_number(percent)
            except ValueError as error:
                raise ValueError(self.env._("%s is not a percentage", percent)) from error
            accounts = self._find_analytic(cache, name.strip())
            if len(accounts) != 1:
                raise ValueError(
                    self.env._("analytic account %s not found", name)
                    if not accounts
                    else self.env._("several analytic accounts %s", name)
                )
            key = str(accounts.id)
            distribution[key] = distribution.get(key, 0.0) + percent
        return distribution

    def _parse_taxes(self, cache, text, type_tax_use=None, account=None):
        """Taxes of a cell by name, label on invoices or description; the whole cell first, then split
        on ``;`` and ``,``. A name shared by a sale and a purchase tax is decided by the type of the
        document, or, on a journal entry, by the VAT account of the row."""
        Tax = self.env["account.tax"]

        def find(name):
            taxes = cache["taxes"].get(name.strip().casefold(), Tax)
            if account and len(taxes) > 1:
                taxes = (
                    taxes.filtered(
                        lambda t: account in (t.invoice_repartition_line_ids | t.refund_repartition_line_ids).account_id
                    )
                    or taxes
                )
            if type_tax_use and len(taxes) > 1:
                taxes = taxes.filtered(lambda t: t.type_tax_use == type_tax_use) or taxes
            return taxes

        taxes = find(text)
        if len(taxes) == 1:
            return taxes
        if taxes:
            raise ValueError(self.env._("several taxes named %s", text))
        result = Tax
        for name in filter(None, (p.strip() for p in re.split(r"[;,]", text))):
            taxes = find(name)
            if not taxes:
                raise ValueError(self.env._("tax %s not found", name))
            if len(taxes) > 1:
                raise ValueError(self.env._("several taxes named %s", name))
            result |= taxes
        return result

    def _resolve_common(self, cache, cells, errors):
        """Resolve the account, partner, journal, currency, analytic and payment journal of a row."""
        resolved = {}
        lookups = (
            ("journal", cache["journals"], self.env._("journal %s not found"), self.env._("several journals %s")),
            (
                "payment_journal",
                cache["journals"],
                self.env._("journal %s not found"),
                self.env._("several journals %s"),
            ),
        )
        for target, table, not_found, several in lookups:
            if target in cells:
                records = table.get(cells[target].casefold())
                if not records:
                    errors.append((target, not_found % cells[target]))
                elif len(records) > 1:
                    errors.append((target, several % cells[target]))
                else:
                    resolved[target] = records
        if "account" in cells:
            accounts = self._find_account(cache, cells["account"])
            if not accounts:
                errors.append(("account", self.env._("account %s not found", cells["account"])))
            elif len(accounts) > 1:
                errors.append(("account", self.env._("several accounts %s", cells["account"])))
            else:
                resolved["account"] = accounts
        if "payment_journal" in resolved and resolved["payment_journal"].type not in ("bank", "cash"):
            errors.append(
                ("payment_journal", self.env._("journal %s is not a bank or cash journal", cells["payment_journal"]))
            )
            resolved.pop("payment_journal")
        if "partner" in cells:
            partners = self._find_partner(cache, cells["partner"])
            if not partners:
                errors.append(("partner", self.env._("partner %s not found", cells["partner"])))
            elif len(partners) > 1:
                errors.append(("partner", self.env._("several partners %s", cells["partner"])))
            else:
                resolved["partner"] = partners
        if "currency" in cells:
            currency = cache["currencies"].get(cells["currency"].casefold())
            if not currency:
                errors.append(("currency", self.env._("currency %s not found or not active", cells["currency"])))
            else:
                resolved["currency"] = currency
        if "analytic" in cells:
            try:
                resolved["analytic_distribution"] = self._parse_analytic(cache, cells["analytic"])
            except ValueError as error:
                errors.append(("analytic", str(error)))
        return resolved

    # --- journal entries and opening balances ---
    def _tax_document_type(self, tax, balance):
        if tax.type_tax_use == "sale":
            return "invoice" if balance <= 0 else "refund"
        if tax.type_tax_use == "purchase":
            return "invoice" if balance >= 0 else "refund"
        return "invoice"

    def _tax_values(self, taxes, account, balance):
        """Tax fields of a journal entry line: a VAT line when the account is the account of a tax
        distribution line of the tax, else a base line; the grid tags are those of the tax."""
        if len(taxes) == 1:
            rep_lines = (taxes.invoice_repartition_line_ids | taxes.refund_repartition_line_ids).filtered(
                lambda r: r.repartition_type == "tax" and r.account_id == account
            )
            if rep_lines:
                document_type = self._tax_document_type(taxes, balance)
                rep_line = rep_lines.filtered(lambda r: r.document_type == document_type)[:1] or rep_lines[:1]
                return {
                    "tax_repartition_line_id": rep_line.id,
                    "tax_tag_ids": [Command.set(rep_line.tag_ids.ids)],
                }
        tags = self.env["account.account.tag"]
        for tax in taxes.flatten_taxes_hierarchy():
            document_type = self._tax_document_type(tax, balance)
            rep_lines = tax.invoice_repartition_line_ids | tax.refund_repartition_line_ids
            tags |= rep_lines.filtered(
                lambda r, d=document_type: r.repartition_type == "base" and r.document_type == d
            ).tag_ids
        return {"tax_ids": [Command.set(taxes.ids)], "tax_tag_ids": [Command.set(tags.ids)]}

    def _entry_line(self, cache, cells, errors, date_value):
        """Values of a journal entry line from a row, or None when the row has errors."""
        company = self.company_id
        resolved = self._resolve_common(cache, cells, errors)
        if "account" not in cells:
            errors.append(("account", self.env._("the account is missing")))
        if "amount" in cells:
            balance = cells["amount"]
        else:
            balance = cells.get("debit", 0.0) - cells.get("credit", 0.0)
        balance = company.currency_id.round(balance)
        account = resolved.get("account")
        receivable_payable = account and account.account_type in ("asset_receivable", "liability_payable")
        if receivable_payable and self.import_type == "opening" and "partner" not in cells:
            errors.append(("partner", self.env._("the partner is required on account %s", account.code)))
        vals = {
            "account_id": account.id if account else False,
            "partner_id": resolved["partner"].id if "partner" in resolved else False,
            "name": cells.get("label") or False,
            "balance": balance,
            "date_maturity": cells.get("date_maturity") or False,
        }
        currency = resolved.get("currency")
        if currency and currency != company.currency_id:
            if "amount_currency" in cells:
                amount_currency = abs(cells["amount_currency"]) * (-1 if balance < 0 else 1)
            elif date_value:
                amount_currency = company.currency_id._convert(balance, currency, company, date_value)
            else:
                amount_currency = 0.0
            vals.update({"currency_id": currency.id, "amount_currency": amount_currency})
        else:
            vals.update({"currency_id": company.currency_id.id, "amount_currency": balance})
        if "analytic_distribution" in resolved:
            vals["analytic_distribution"] = resolved["analytic_distribution"]
        if "tax" in cells and account:
            # resolved per entry, once all its rows are read (see _resolve_entry_taxes)
            vals["_tax_text"] = cells["tax"]
        vals["_journal"] = resolved.get("journal")
        return vals

    def _parse_entries(self, data, mapped, first_row):
        """Group the rows of journal entries (or of the opening balance) into documents."""
        cache = self._lookup_cache()
        documents = {}
        for row_number, values in enumerate(data, start=first_row):
            cells, errors = self._read_cells(mapped, values)
            if self.import_type == "opening":
                if "account" not in cells:
                    continue  # blank, title or total row
                key = "opening"
            else:
                if "account" not in cells and "ref" not in cells:
                    continue  # blank or total row
                date_value = cells.get("date") or self.date
                key = (cells.get("ref") or "", str(date_value or ""), (cells.get("journal") or "").casefold())
            date_value = self.date if self.import_type == "opening" else (cells.get("date") or self.date)
            line = self._entry_line(cache, cells, errors, date_value)
            document = documents.setdefault(
                key,
                {"key": key, "rows": [], "date": date_value, "ref": cells.get("ref") or self.ref, "journal": None},
            )
            journal = line.pop("_journal") or self.journal_id
            if not document["journal"]:
                document["journal"] = journal
            if not date_value:
                errors.append(("date", self.env._("the date is missing")))
            if not journal:
                errors.append(("journal", self.env._("the journal is missing")))
            document["rows"].append({"row_number": row_number, "cells": cells, "vals": line, "errors": errors})
        for document in documents.values():
            self._resolve_entry_taxes(cache, document)
            self._check_entry_document(document)
        return list(documents.values())

    def _resolve_entry_taxes(self, cache, document):
        """Set the taxes of the rows of an entry. A tax name shared by a sale and a purchase tax is
        decided by the VAT line of the entry (its account is the account of the tax), so a reversal
        keeps the type of the tax; the side of the line (debit = purchase) is only the fallback."""
        Account = self.env["account.account"]
        tax_rows = [row for row in document["rows"] if "_tax_text" in row["vals"]]
        type_by_text = {}
        for row in tax_rows:
            account = Account.browse(row["vals"]["account_id"])
            try:
                taxes = self._parse_taxes(cache, row["vals"]["_tax_text"], account=account)
            except ValueError:
                continue
            tax_accounts = (
                (taxes.invoice_repartition_line_ids | taxes.refund_repartition_line_ids)
                .filtered(lambda r: r.repartition_type == "tax")
                .account_id
            )
            if len(taxes) == 1 and account in tax_accounts:
                type_by_text.setdefault(row["vals"]["_tax_text"].strip().casefold(), taxes.type_tax_use)
        for row in tax_rows:
            vals = row["vals"]
            text = vals.pop("_tax_text")
            account = Account.browse(vals["account_id"])
            balance = vals["balance"]
            type_tax_use = type_by_text.get(text.strip().casefold()) or ("purchase" if balance > 0 else "sale")
            try:
                taxes = self._parse_taxes(cache, text, type_tax_use, account)
                if taxes:
                    vals.update(self._tax_values(taxes, account, balance))
            except ValueError as error:
                row["errors"].append(("tax", str(error)))

    def _check_entry_document(self, document):
        company = self.company_id
        rows = document["rows"]
        total = company.currency_id.round(sum(row["vals"]["balance"] for row in rows))
        difference = formatLang(self.env, total, currency_obj=company.currency_id)
        document["errors"] = []
        accounts = self.env["account.account"].browse(
            [row["vals"]["account_id"] for row in rows if row["vals"]["account_id"]]
        )
        # the counterpart line exists only when the balances differ
        if self.import_type == "opening" and self.counterpart_account_id and not company.currency_id.is_zero(total):
            accounts |= self.counterpart_account_id
        if len(set(accounts.mapped(lambda a: a.account_type == "off_balance"))) > 1:
            document["errors"].append(
                (
                    "account",
                    self.env._(
                        "off-balance accounts (%s) cannot be mixed with balance sheet accounts in one entry",
                        ", ".join(accounts.filtered(lambda a: a.account_type == "off_balance").mapped("code")),
                    ),
                )
            )
        if self.import_type == "opening" and not company.currency_id.is_zero(total):
            if self.counterpart_account_id:
                document["counterpart"] = -total
            else:
                document["errors"].append(
                    (
                        "debit",
                        self.env._(
                            "the debit and credit balances differ by %(difference)s; set a counterpart account",
                            difference=difference,
                        ),
                    )
                )
        elif not company.currency_id.is_zero(total):
            document["errors"].append(
                (
                    "debit",
                    self.env._("the entry is not balanced: debit - credit = %(difference)s", difference=difference),
                )
            )
        journal = document["journal"]
        if document["date"] and journal:
            has_tax = any(row["vals"].get("tax_ids") or row["vals"].get("tax_repartition_line_id") for row in rows)
            locks = company._get_violated_lock_dates(document["date"], has_tax, journal)
            if locks:
                document["errors"].append(
                    (
                        "date",
                        self.env._(
                            "%(date)s is in a locked period (%(lock)s)",
                            date=format_date(self.env, document["date"]),
                            lock=company._format_lock_dates(locks),
                        ),
                    )
                )

    # --- invoices ---
    @api.model
    def _parse_move_type(self, text):
        key = text.strip().casefold()
        for move_type, values in MOVE_TYPE_GUESS.items():
            if key in values:
                return move_type
        raise ValueError(text)

    def _default_invoice_journal(self, move_type):
        journal_type = "sale" if move_type in ("out_invoice", "out_refund") else "purchase"
        if self.journal_id.type == journal_type:
            return self.journal_id
        return self.env["account.journal"].search(
            [*self.env["account.journal"]._check_company_domain(self.company_id), ("type", "=", journal_type)],
            limit=1,
        )

    def _parse_invoices(self, data, mapped, first_row):
        cache = self._lookup_cache()
        documents = {}
        header_targets = ("move_type", "invoice_date", "date", "date_maturity", "partner", "journal", "currency")
        header_targets += ("payment_amount", "payment_date", "payment_journal")
        for row_number, values in enumerate(data, start=first_row):
            cells, errors = self._read_cells(mapped, values)
            if "ref" not in cells:
                continue  # blank or total row
            if "move_type" in cells:
                try:
                    cells["move_type"] = self._parse_move_type(cells["move_type"])
                except ValueError:
                    errors.append(("move_type", self.env._("%s is not a document type", cells["move_type"])))
                    cells.pop("move_type")
            resolved = self._resolve_common(cache, cells, errors)
            document = documents.setdefault(
                cells["ref"], {"key": cells["ref"], "rows": [], "header": {}, "resolved": {}, "errors": []}
            )
            # header values: the first row that has them; a different value on another row is an error
            for target in header_targets:
                if target not in cells:
                    continue
                value = resolved.get(target, cells[target])
                if target not in document["header"]:
                    document["header"][target] = value
                elif document["header"][target] != value:
                    errors.append((target, self.env._("different from the first row of invoice %s", cells["ref"])))
            move_type = document["header"].get("move_type") or self.move_type
            line = {"quantity": cells.get("quantity", 1.0), "price_unit": cells.get("price_unit", 0.0)}
            if "discount" in cells:
                line["discount"] = cells["discount"]
            if cells.get("label"):
                line["name"] = cells["label"]
            if "product" in cells:
                products = self._find_product(cache, cells["product"])
                if len(products) != 1:
                    errors.append(
                        (
                            "product",
                            self.env._("product %s not found", cells["product"])
                            if not products
                            else self.env._("several products %s", cells["product"]),
                        )
                    )
                else:
                    line["product_id"] = products.id
            if "account" in resolved:
                line["account_id"] = resolved["account"].id
            elif "product" not in cells:
                errors.append(("account", self.env._("set the account or the product of the line")))
            if "price_unit" not in cells:
                errors.append(("price_unit", self.env._("the unit price is missing")))
            if "tax" in mapped:
                try:
                    type_tax_use = "sale" if move_type.startswith("out_") else "purchase"
                    taxes = self._parse_taxes(cache, cells["tax"], type_tax_use) if "tax" in cells else False
                    line["tax_ids"] = [Command.set(taxes.ids if taxes else [])]
                except ValueError as error:
                    errors.append(("tax", str(error)))
            if "analytic_distribution" in resolved:
                line["analytic_distribution"] = resolved["analytic_distribution"]
            document["rows"].append({"row_number": row_number, "cells": cells, "vals": line, "errors": errors})
        for document in documents.values():
            self._check_invoice_document(document)
        return list(documents.values())

    def _invoice_line_has_tax(self, line, move_type):
        """Taxes of the Taxes column, else the default taxes of the product (a line without product
        and without the Taxes column has no tax)."""
        if "tax_ids" in line:
            return bool(line["tax_ids"][0][2])
        product = self.env["product.product"].browse(line.get("product_id"))
        taxes = product.taxes_id if move_type.startswith("out_") else product.supplier_taxes_id
        return bool(taxes.filtered(lambda t: t.company_id == self.company_id or not t.company_id))

    def _check_invoice_document(self, document):
        header = document["header"]
        errors = document["errors"]
        move_type = header.get("move_type") or self.move_type
        header["move_type"] = move_type
        if "partner" not in header:
            errors.append(("partner", self.env._("the partner is missing")))
        journal = header.get("journal") or self._default_invoice_journal(move_type)
        journal_type = "sale" if move_type in ("out_invoice", "out_refund") else "purchase"
        if not journal or journal.type != journal_type:
            errors.append(("journal", self.env._("no %s journal for this document", journal_type)))
        header["journal"] = journal
        off_balance = (
            self.env["account.account"]
            .browse([row["vals"]["account_id"] for row in document["rows"] if row["vals"].get("account_id")])
            .filtered(lambda a: a.account_type == "off_balance")
        )
        if off_balance:
            errors.append(
                (
                    "account",
                    self.env._(
                        "off-balance accounts (%s) cannot be used on an invoice", ", ".join(off_balance.mapped("code"))
                    ),
                )
            )
        invoice_date = header.get("invoice_date") or self.date or fields.Date.context_today(self)
        header["invoice_date"] = invoice_date
        accounting_date = header.get("date") or invoice_date
        has_tax = any(self._invoice_line_has_tax(row["vals"], header["move_type"]) for row in document["rows"])
        if journal:
            locks = self.company_id._get_violated_lock_dates(accounting_date, has_tax, journal)
            if locks:
                errors.append(
                    (
                        "date" if "date" in header else "invoice_date",
                        self.env._(
                            "%(date)s is in a locked period (%(lock)s)",
                            date=format_date(self.env, accounting_date),
                            lock=self.company_id._format_lock_dates(locks),
                        ),
                    )
                )
        if header.get("payment_amount"):
            if not self.post:
                errors.append(("payment_amount", self.env._("a payment needs the invoice posted")))
            payment_journal = header.get("payment_journal") or self.payment_journal_id
            if not payment_journal:
                errors.append(("payment_journal", self.env._("the payment journal is missing")))
            payment_date = header.get("payment_date") or invoice_date
            header["payment_date"] = payment_date
            header["payment_journal"] = payment_journal
            if payment_journal:
                locks = self.company_id._get_violated_lock_dates(payment_date, False, payment_journal)
                if locks:
                    errors.append(
                        (
                            "payment_date",
                            self.env._(
                                "%(date)s is in a locked period (%(lock)s)",
                                date=format_date(self.env, payment_date),
                                lock=self.company_id._format_lock_dates(locks),
                            ),
                        )
                    )

    def _parse_documents(self):
        """Read the file and return the documents with their rows and errors; nothing is written."""
        self.ensure_one()
        mapped = self._mapped_targets()
        if self.import_type == "opening":
            if not self.date:
                raise UserError(self.env._("Set the date of the opening balance."))
            if not self.journal_id:
                raise UserError(self.env._("Set the journal of the opening balance."))
        __, data = self._split_header(self._read_file_rows())
        first_row = 2 if self.has_header else 1
        if self.import_type == "invoice":
            documents = self._parse_invoices(data, mapped, first_row)
        else:
            documents = self._parse_entries(data, mapped, first_row)
        if not documents:
            raise UserError(self.env._("The file has no rows to import."))
        return documents

    # ------------------------------------------------------------------
    # Preview (dry run)
    # ------------------------------------------------------------------
    def _document_label(self, document):
        key = document["key"]
        if isinstance(key, tuple):
            return " / ".join(part for part in key if part)
        return key if key != "opening" else (self.ref or self.env._("Opening balance"))

    def action_preview(self):
        self.ensure_one()
        documents = self._parse_documents()
        rows = []
        for document in documents:
            doc_errors = document["errors"]
            row_errors = [row for row in document["rows"] if row["errors"]]
            for row in document["rows"]:
                errors = row["errors"] or doc_errors
                status = "ok"
                column = message = False
                if errors:
                    status = "error"
                    column = self._target_label(errors[0][0])
                    message = "; ".join(f"{self._target_label(target)}: {text}" for target, text in errors)
                elif row_errors:
                    status = "document"
                    message = self.env._("Error on row %s of the document", row_errors[0]["row_number"])
                vals = row["vals"]
                rows.append(
                    {
                        "row_number": row["row_number"],
                        "doc_key": self._document_label(document),
                        "account_ref": row["cells"].get("account") or row["cells"].get("product") or "",
                        "partner_ref": row["cells"].get("partner") or "",
                        "label": row["cells"].get("label") or "",
                        "amount": vals.get("balance", vals.get("quantity", 0.0) * vals.get("price_unit", 0.0)),
                        "status": status,
                        "column": column,
                        "message": message,
                    }
                )
        self.write({"row_ids": [Command.clear()] + [Command.create(vals) for vals in rows], "state": "preview"})
        return self._reopen()

    def action_back(self):
        self.ensure_one()
        self.write({"row_ids": [Command.clear()], "state": "map"})
        return self._reopen()

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------
    @api.model
    def _has_errors(self, document):
        return bool(document["errors"] or any(row["errors"] for row in document["rows"]))

    def _error_report(self, documents, limit=10):
        lines = []
        for document in documents:
            for row in document["rows"]:
                for target, text in row["errors"] or document["errors"]:
                    lines.append(
                        self.env._(
                            "Row %(row)s, column %(column)s: %(message)s",
                            row=row["row_number"],
                            column=self._target_label(target),
                            message=text,
                        )
                    )
        more = len(lines) - limit
        report = "\n".join(lines[:limit])
        if more > 0:
            report += "\n" + self.env._("... and %s more", more)
        return report

    def action_import(self):
        self.ensure_one()
        documents = self._parse_documents()
        invalid = [document for document in documents if self._has_errors(document)]
        if invalid and not self.skip_errors:
            raise UserError(
                self.env._(
                    "%(count)s documents have errors. Fix the file or tick Skip Documents With Errors.\n\n%(report)s",
                    count=len(invalid),
                    report=self._error_report(invalid),
                )
            )
        valid = [document for document in documents if not self._has_errors(document)]
        if not valid:
            raise UserError(self.env._("There are no valid documents to import."))
        if self.import_type == "invoice":
            moves = self._create_invoices(valid)
        else:
            moves = self._create_entries(valid)
        self._attach_file(moves)
        return self._action_open_moves(moves)

    def _action_open_moves(self, moves):
        """Open the imported documents with the list of their kind (journal entries or invoices)."""
        move_types = set(moves.mapped("move_type"))
        if move_types <= {"out_invoice", "out_refund"}:
            xml_id = "account.action_move_out_invoice_type"
        elif move_types <= {"in_invoice", "in_refund"}:
            xml_id = "account.action_move_in_invoice_type"
        else:
            xml_id = "account.action_move_journal_line"
        action = self.env["ir.actions.act_window"]._for_xml_id(xml_id)
        action.update({"domain": [("id", "in", moves.ids)], "context": {"create": False}})
        return action

    def _create_entries(self, documents):
        company = self.company_id
        move_vals = []
        for document in documents:
            lines = [dict(row["vals"]) for row in document["rows"]]
            # base amount of each tax line: the signed balance of the base lines of its tax
            for line in lines:
                if line.get("tax_repartition_line_id"):
                    tax = self.env["account.tax.repartition.line"].browse(line["tax_repartition_line_id"]).tax_id
                    line["tax_base_amount"] = sum(
                        base["balance"] for base in lines if base.get("tax_ids") and tax.id in base["tax_ids"][0][2]
                    )
            if document.get("counterpart"):
                amount = document["counterpart"]
                lines.append(
                    {
                        "account_id": self.counterpart_account_id.id,
                        "name": self.env._("Opening balance counterpart"),
                        "balance": amount,
                        "currency_id": company.currency_id.id,
                        "amount_currency": amount,
                    }
                )
            ref = document["ref"] or (self.env._("Opening balance") if self.import_type == "opening" else False)
            move_vals.append(
                {
                    "move_type": "entry",
                    "company_id": company.id,
                    "journal_id": document["journal"].id,
                    "date": document["date"],
                    "ref": ref,
                    "line_ids": [Command.create(line) for line in lines],
                }
            )
        # the amounts and the taxes come from the file: the tax lines are not recomputed
        moves = (
            self.env["account.move"]
            .with_company(company)
            .with_context(skip_invoice_sync=True, check_move_validity=False)
            .create(move_vals)
        )
        if self.post:
            moves.action_post()
        return moves

    def _create_invoices(self, documents):
        company = self.company_id
        moves = self.env["account.move"]
        for document in documents:
            header = document["header"]
            vals = {
                "move_type": header["move_type"],
                "company_id": company.id,
                "journal_id": header["journal"].id,
                "partner_id": header["partner"].id,
                "invoice_date": header["invoice_date"],
                "ref": document["key"],
                "payment_reference": document["key"],
                "invoice_line_ids": [Command.create(row["vals"]) for row in document["rows"]],
            }
            if header.get("date"):
                vals["date"] = header["date"]
            if header.get("currency"):
                vals["currency_id"] = header["currency"].id
            if header.get("date_maturity"):
                vals["invoice_payment_term_id"] = False
                vals["invoice_date_due"] = header["date_maturity"]
            move = self.env["account.move"].with_company(company).create(vals)
            if self.post:
                move.action_post()
                if header.get("payment_amount"):
                    self._register_payment(move, header)
            moves |= move
        return moves

    def _register_payment(self, move, header):
        register = (
            self.env["account.payment.register"]
            .with_context(active_model="account.move", active_ids=move.ids)
            .create(
                {
                    "amount": abs(header["payment_amount"]),
                    "payment_date": header["payment_date"],
                    "journal_id": header["payment_journal"].id,
                    "currency_id": move.currency_id.id,
                }
            )
        )
        register._create_payments()

    def _attach_file(self, moves):
        """Keep the source file on every imported document."""
        self.env["ir.attachment"].create(
            [
                {
                    "name": self.file_name or "import",
                    "datas": self.file,
                    "res_model": "account.move",
                    "res_id": move.id,
                }
                for move in moves
            ]
        )


class ImportLinesAccountWizardColumn(models.TransientModel):
    _name = "import.lines.account.wizard.column"
    _description = "Import Journal Entries Wizard Column"
    _order = "column_index"

    wizard_id = fields.Many2one("import.lines.account.wizard", required=True, ondelete="cascade")
    column_index = fields.Integer("Column", readonly=True)
    header = fields.Char("Title", readonly=True)
    sample = fields.Char("First Value", readonly=True)
    target = fields.Selection(TARGET_SELECTION, string="Import As")


class ImportLinesAccountWizardRow(models.TransientModel):
    _name = "import.lines.account.wizard.row"
    _description = "Import Journal Entries Wizard Row"
    _order = "row_number"

    wizard_id = fields.Many2one("import.lines.account.wizard", required=True, ondelete="cascade")
    row_number = fields.Integer("Row")
    doc_key = fields.Char("Document")
    account_ref = fields.Char("Account / Product")
    partner_ref = fields.Char("Partner")
    label = fields.Char()
    amount = fields.Float(digits="Account")
    status = fields.Selection(ROW_STATUS, required=True, default="ok")
    column = fields.Char()
    message = fields.Char()
