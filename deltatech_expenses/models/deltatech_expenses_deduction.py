# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from copy import deepcopy

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class DeltatechExpensesDeduction(models.Model):
    _name = "deltatech.expenses.deduction"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Expenses Deduction"
    _order = "date_expense desc, id desc"
    _rec_name = "number"
    _check_company_auto = True

    @api.model
    def _default_journal(self):
        if self.env.context.get("default_journal_id", False):
            return self.env["account.journal"].browse(self.env.context.get("default_journal_id"))

        domain = [("type", "=", "cash"), ("company_id", "=", self.env.company.id)]
        # sudo: angajatul nu are drept de citire pe jurnale, dar decontul trebuie să poată fi creat;
        # se returnează doar valoarea implicită (jurnalul de casă), fără a-i da acces la contabilitate
        return self.env["account.journal"].sudo().search(domain, limit=1).sudo(False)

    @api.model
    def _default_journal_diem(self):
        if self.env.context.get("default_journal_diem_id", False):
            return self.env["account.journal"].browse(self.env.context.get("default_journal_diem_id"))

        domain = [("type", "=", "general"), ("company_id", "=", self.env.company.id)]
        # sudo: vezi `_default_journal`
        return self.env["account.journal"].sudo().search(domain, limit=1).sudo(False)

    @api.model
    def _default_account_diem(self):
        # `account.account` are `company_ids` (many2many) în O19, nu `company_id` — căutarea pe
        # `company_id` arunca ValueError, prins tăcut de un `except Exception` care mascase
        # complet eroarea; contul de diurnă implicit nu se completa niciodată automat (runda 2,
        # tichet POPVAL-COS).
        account_pool = self.env["account.account"]
        account_id = account_pool.search(
            [("code", "=ilike", "625%"), ("company_ids", "in", self.env.company.id)], limit=1
        )  # Cheltuieli cu deplasari
        if not account_id:
            account_id = account_pool.search(
                [("account_type", "=", "expense"), ("company_ids", "in", self.env.company.id)], limit=1
            )
        return account_id

    number = fields.Char(string="Number", size=32, readonly=True, default="/")
    state = fields.Selection(
        [("draft", "Draft"), ("advance", "Advance"), ("done", "Done"), ("cancel", "Cancelled")],
        string="Status",
        index=True,
        readonly=True,
        tracking=True,
        default="draft",
        copy=False,
        help=" * The 'Draft' status is used when a user is encoding a new and unconfirmed expenses deduction. \
            \n* The 'Done' status is set automatically when the expenses deduction is confirm.  \
            \n* The 'Cancelled' status is used when user cancel expenses deduction.",
    )
    approved_by_id = fields.Many2one(
        "res.users",
        string="Aprobat de",
        readonly=True,
        copy=False,
        help="Utilizatorul care a validat avansul (rol Aprobator).",
    )
    accounted_by_id = fields.Many2one(
        "res.users",
        string="Contabilizat de",
        readonly=True,
        copy=False,
        help="Utilizatorul care a finalizat/contabilizat decontul (rol Contabil).",
    )
    date_expense = fields.Date(
        string="Expense Date",
        # readonly=True,
        # states={"draft": [("readonly", False)], "advance": [("readonly", False)]},
        index=True,
    )
    date_advance = fields.Date(
        string="Advance Date",
        required=True,
        # fără note de plată (expenses_no_payment_moves) avansul nu trece prin decont: data e doar informativă
        default=fields.Date.context_today,
        # readonly=True,
        # states={"draft": [("readonly", False)]}
    )
    travel_order = fields.Char(
        string="Travel Order",
        # readonly=True,
        # states={"draft": [("readonly", False)]}
    )

    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Employee Partner",
        related="employee_id.work_contact_id",
        store=True,
        help="Partenerul asociat angajatului (work_contact_id), folosit pentru notele contabile.",
    )

    expenses_line_ids = fields.One2many(
        "deltatech.expenses.deduction.line",
        "expenses_deduction_id",
        string="Expenses",
        # readonly=True,
        # states={"advance": [("readonly", False)]},
    )

    voucher_ids = fields.One2many(
        "account.move",
        "expenses_deduction_id",
        string="Vouchers",
        domain=[("move_type", "=", "in_receipt")],
        context={"default_move_type": "in_receipt"},
        # readonly=True,
        # states={"draft": [("readonly", False)]},
    )

    payment_ids = fields.One2many(
        "account.payment",
        "expenses_deduction_id",
        string="Payments",
        domain=[("payment_type", "=", "outbound")],
        context={"default_type": "outbound"},
        readonly=True,
    )

    note = fields.Text(string="Note")
    amount = fields.Monetary(string="Total Amount", compute="_compute_amount")
    amount_vouchers = fields.Monetary(string="Vouchers Amount", compute="_compute_amount")
    advance = fields.Monetary(
        string="Advance",
        readonly=True,
        # states={"draft": [("readonly", False)]}
    )

    difference = fields.Monetary(string="Difference", compute="_compute_amount")

    # Moneda decontului: a jurnalului de casă (casa în valută, 5314) sau a companiei. Avansul, liniile,
    # diurna și diferența sunt în această monedă; fiecare notă contabilă poartă suma în valută și
    # contravaloarea în moneda companiei la cursul BNR din data ei (OMFP 1802/2014 pct. 319).
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        compute="_compute_currency",
        store=True,
        readonly=False,
        precompute=True,
    )
    company_currency_id = fields.Many2one(related="company_id.currency_id", string="Company Currency")
    is_foreign_currency = fields.Boolean(compute="_compute_is_foreign_currency")

    # Cum ajung banii la angajat: din casă (cash), prin virament pe cardul lui personal (transfer)
    # sau deloc — cheltuielile se plătesc direct cu cardul firmei (company_card), fără avans pe 542.
    settlement_mode = fields.Selection(
        [("cash", "Cash"), ("transfer", "Bank transfer (personal card)"), ("company_card", "Company card")],
        string="Settlement Mode",
        required=True,
        default="cash",
        tracking=True,
    )
    journal_id = fields.Many2one(
        "account.journal",
        string="Payment Journal",
        required=True,
        readonly=True,
        # states={"draft": [("readonly", False)]},
        default=lambda self: self._default_journal(),
        check_company=True,
        help="Journal of the advance and of the difference: the cash journal, or the bank journal for a "
        "bank transfer to the personal card of the employee.",
    )
    card_journal_id = fields.Many2one(
        "account.journal",
        string="Company Card Journal",
        domain="[('type', 'in', ('bank', 'credit')), ('company_id', '=', company_id)]",
        check_company=True,
        help="Bank journal of the company card used by the employee: the receipts are settled on its "
        "outstanding payments account (5125), matched later with the bank statement.",
    )
    expense_journal_id = fields.Many2one("account.journal", string="Expense Journal")

    journal_diem_id = fields.Many2one(
        "account.journal",
        string="Diem Journal",
        default=lambda self: self._default_journal_diem(),
    )

    account_diem_id = fields.Many2one(
        "account.account",
        string="Diem Account",
        required=True,
        readonly=True,
        # states={"draft": [("readonly", False)], "advance": [("readonly", False)]},
        default=lambda self: self._default_account_diem(),
    )

    move_id = fields.Many2one("account.move", string="Account Entry", readonly=True, copy=False)
    # move_ids = fields.One2many("account.move.line", related="move_id.line_ids", string="Journal Items", readonly=True)
    move_ids = fields.Many2many("account.move.line", string="Journal Items", readonly=True, compute="_compute_move_ids")

    diem = fields.Monetary(
        string="Diem",
        readonly=True,
        # states={"draft": [("readonly", False)], "advance": [("readonly", False)]},
        default=42.5,
    )
    # zecimal: diurna externă se acordă și pe fracțiuni de zi (50% până la 12 ore, HG 518/1995 art. 7^1)
    days = fields.Float(
        string="Days",
        digits=(16, 1),
        readonly=True,
        # states={"draft": [("readonly", False)], "advance": [("readonly", False)]},
    )

    total_diem = fields.Monetary(string="Total Diem", compute="_compute_amount")

    # Fără note de plată: decontul înregistrează doar cheltuielile pe 542 (angajatul ca partener); avansurile
    # și restituirile se înregistrează din casă / bancă, iar soldul se urmărește pe fișa 542 per angajat.
    # Varianta vine din jurnalul pe care ajung banii la angajat (bifa de pe jurnal) și se păstrează pe decont:
    # un decont trecut de Ciornă nu-și mai schimbă fluxul dacă bifa jurnalului se schimbă ulterior.
    no_payment_moves = fields.Boolean(
        string="Advance and Settlement via Bank Statement / Cash Register",
        compute="_compute_no_payment_moves",
        store=True,
        precompute=True,
        readonly=True,
    )
    employee_balance = fields.Monetary(
        string="Employee Balance (542)",
        compute="_compute_employee_balance",
        currency_field="employee_balance_currency_id",
        help="Balance of the employee on the advances account (542) of this expense report, all expense reports "
        "and cash / bank operations included: debit = the employee still has to justify, credit = the company "
        "owes the employee. On a 542 account in a foreign currency, the balance is in that currency.",
    )
    employee_balance_currency_id = fields.Many2one("res.currency", compute="_compute_employee_balance")

    def _settlement_journal(self):
        """Jurnalul pe care ajung banii la angajat: jurnalul cardului firmei sau jurnalul de plată."""
        self.ensure_one()
        return self.card_journal_id if self.settlement_mode == "company_card" else self.journal_id

    @api.depends("settlement_mode", "journal_id", "card_journal_id")
    def _compute_no_payment_moves(self):
        for expenses in self:
            # sudo: angajatul și aprobatorul completează decontul fără drept de citire pe jurnale
            expenses.no_payment_moves = expenses._settlement_journal().sudo().expenses_no_payment_moves

    def _employee_balance_domain(self):
        self.ensure_one()
        return [
            ("account_id", "=", self.sudo().expense_journal_id.default_account_id.id),
            ("partner_id", "=", self.partner_id.id),
            ("company_id", "=", self.company_id.id),
            ("parent_state", "=", "posted"),
        ]

    @api.depends("partner_id", "expense_journal_id", "company_id", "state")
    def _compute_employee_balance(self):
        for expenses in self:
            # contul 542 se citește cu sudo: aprobatorul nu are neapărat drept de citire pe jurnale
            account = expenses.sudo().expense_journal_id.default_account_id
            company_currency = expenses.company_id.currency_id
            # pe un 542 în valută soldul angajatului se urmărește în valuta contului (reevaluat lunar)
            in_currency = account.currency_id and account.currency_id != company_currency
            expenses.employee_balance_currency_id = account.currency_id if in_currency else company_currency
            if not account or not expenses.partner_id:
                expenses.employee_balance = 0.0
                continue
            # doar suma: angajatul și aprobatorul completează decontul fără drept de citire pe notele contabile
            aggregate = "amount_currency:sum" if in_currency else "balance:sum"
            groups = (
                self.env["account.move.line"]
                .sudo()
                ._read_group(expenses._employee_balance_domain(), aggregates=[aggregate])
            )
            expenses.employee_balance = groups[0][0] if groups else 0.0

    def action_view_employee_balance(self):
        """Fișa contului 542 a angajatului: notele postate, cu soldul cumulat."""
        self.ensure_one()
        account = self.expense_journal_id.default_account_id
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("%(account)s - %(employee)s", account=account.code, employee=self.partner_id.name),
            "res_model": "account.move.line",
            "view_mode": "list,form",
            "views": [
                (self.env.ref("deltatech_expenses.view_move_line_tree_employee_balance").id, "list"),
                (False, "form"),
            ],
            "domain": self._employee_balance_domain(),
            "context": {"create": False, "search_default_posted": 1},
        }

    def _compute_move_ids(self):
        for expenses in self:
            move_lines = expenses.move_id.line_ids
            domain = [("expenses_deduction_id", "=", expenses.id)]
            moves = self.env["account.move"].search(domain)
            move_lines |= moves.mapped("line_ids")
            expenses.move_ids = move_lines

    @api.onchange("date_advance")
    def onchange_date_advance(self):
        if not self.date_expense or self.date_advance > self.date_expense:
            self.date_expense = self.date_advance

    @api.depends(
        "expenses_line_ids.amount",
        "expenses_line_ids.type",
        "expenses_line_ids.tax_amount",
        "expenses_line_ids.price_subtotal",
        "days",
        "diem",
        "advance",
        "settlement_mode",
    )
    def _compute_amount(self):
        for expense in self:
            total = 0.0
            diem_lines = 0.0
            for line in expense.expenses_line_ids:
                if line.type == "per_diem":
                    # linia de diurnă nu e chitanță: se adaugă la diurna din antet
                    diem_lines += line.amount
                else:
                    total += line.tax_amount + line.price_subtotal

            expense.amount_vouchers = total
            expense.total_diem = expense.days * expense.diem + diem_lines
            expense.amount = expense.amount_vouchers + expense.total_diem

            # cu cardul firmei chitanțele sunt plătite direct furnizorilor: angajatului i se datorează doar diurna
            owed = expense.total_diem if expense.settlement_mode == "company_card" else expense.amount
            expense.difference = owed - expense.advance

    @api.onchange("settlement_mode")
    def _onchange_settlement_mode(self):
        journal_type = "bank" if self.settlement_mode == "transfer" else "cash"
        # sudo: angajatul completează decontul fără drept de citire pe jurnale (doar valoarea se păstrează)
        if self.journal_id.sudo().type != journal_type:
            self.journal_id = (
                self.env["account.journal"]
                .sudo()
                .search(
                    [("type", "=", journal_type), ("company_id", "=", (self.company_id or self.env.company).id)],
                    limit=1,
                )
                .sudo(False)
            )
        if self.settlement_mode == "company_card":
            self.advance = 0.0
            if not self.card_journal_id:
                self.card_journal_id = self._employee_card_journal()

    @api.onchange("employee_id")
    def _onchange_employee_card(self):
        # mereu, și gol când noul angajat nu are card: altfel ar rămâne cardul angajatului precedent
        self.card_journal_id = self._employee_card_journal()

    def _employee_card_journal(self):
        """Jurnalul cardului de firmă de pe angajat: câmpul e vizibil doar contabilității, dar angajatul
        și aprobatorul își completează decontul, deci se citește cu sudo (doar valoarea jurnalului).
        Se propune doar dacă e al companiei decontului (check_company l-ar refuza abia la salvare)."""
        card_journal = self.employee_id.sudo().expenses_card_journal_id
        if card_journal.company_id != (self.company_id or self.env.company):
            return self.env["account.journal"]
        return card_journal.sudo(False)

    @api.depends("journal_id", "card_journal_id", "settlement_mode", "company_id")
    def _compute_currency(self):
        for expense in self:
            # cu cardul firmei chitanțele se decontează pe jurnalul cardului: moneda lui e moneda decontului
            # sudo: moneda jurnalului se citește și pentru angajatul fără drept de citire pe jurnale
            journal = expense._settlement_journal().sudo()
            expense.currency_id = journal.currency_id or expense.company_id.currency_id

    def _settlement_label(self):
        """Eticheta liniilor de decontare pe 542: fără avans pe decont (avansul și lichidarea prin extras
        sau casă) nu e o decontare de avans, ci a cheltuielilor."""
        self.ensure_one()
        return self.env._("Decontare cheltuieli") if self.no_payment_moves else self.env._("Decontare avans")

    def _account_542_matches_currency(self, account=None):
        """Fără note de plată soldul 542 al angajatului se reportează între luni: în valută el se
        reevaluează lunar (OMFP 1802/2014 pct. 322) doar pe un cont 542 analitic cu valuta setată pe cont,
        cum îl ia reevaluarea din localizare; un decont în lei rămâne pe 542 fără valută."""
        self.ensure_one()
        if account is None:
            account = self.sudo().expense_journal_id.default_account_id
        if self.currency_id != self.company_id.currency_id:
            return account.currency_id == self.currency_id
        return not account.currency_id or account.currency_id == self.company_id.currency_id

    @api.onchange("currency_id")
    def _onchange_currency_expense_journal(self):
        """Propune jurnalul de avansuri al cărui cont 542 e în valuta decontului."""
        account = self.expense_journal_id.default_account_id
        if not self.no_payment_moves or not account or self._account_542_matches_currency():
            return
        journals = self.env["account.journal"].search(
            [
                ("type", "=", self.expense_journal_id.type),
                ("company_id", "=", self.company_id.id),
                ("default_account_id.code", "=like", f"{account.code[:3]}%"),
            ]
        )
        journal = journals.filtered(lambda j: self._account_542_matches_currency(j.default_account_id))[:1]
        if journal:
            self.expense_journal_id = journal

    @api.depends("currency_id", "company_id")
    def _compute_is_foreign_currency(self):
        for expense in self:
            expense.is_foreign_currency = expense.currency_id != expense.company_id.currency_id

    def _to_company_currency(self, amount, date):
        """Contravaloarea în moneda companiei a unei sume în moneda decontului, la cursul BNR din `date`."""
        self.ensure_one()
        company = self.company_id or self.env.company
        if not self.currency_id or self.currency_id == company.currency_id:
            return amount
        return self.currency_id._convert(amount, company.currency_id, company, date or fields.Date.context_today(self))

    def _move_line_vals(self, amount, date, balance=None, **vals):
        """Valori pentru o linie de notă contabilă: `amount` e în moneda decontului (pozitiv = debit,
        negativ = credit); `balance` (moneda companiei) se calculează la cursul din `date` dacă lipsește."""
        self.ensure_one()
        if balance is None:
            balance = self._to_company_currency(amount, date)
        vals.update({"currency_id": self.currency_id.id, "amount_currency": amount, "balance": balance})
        return vals

    def _deduction_label(self):
        """Numele decontului în mesaje: numărul, iar înainte de avans (număr „/”) angajatul și data avansului."""
        self.ensure_one()
        if self.number and self.number != "/":
            return self.number
        return f"{self.employee_id.name or ''} ({self.date_advance or ''})"

    def _get_liquidity_account(self, journal, outbound=True):
        """Contul pe care ies (outbound) sau intră banii prin `journal`: contul casei, iar pentru un
        jurnal de bancă / card contul de plăți / încasări în curs al metodei de plată (5125), ca nota
        să se reconcilieze cu linia din extras — o notă direct pe 5121 s-ar dubla cu cea a extrasului."""
        self.ensure_one()
        if journal.type == "cash":
            return journal.default_account_id
        method_lines = journal.outbound_payment_method_line_ids if outbound else journal.inbound_payment_method_line_ids
        account = method_lines.payment_account_id[:1]
        if not account:
            raise UserError(
                self.env._(
                    "Set an outstanding %(direction)s account (5125) on the %(direction)s payment method of the "
                    "journal %(journal)s: the payments of the expenses deduction %(number)s are posted on it and "
                    "matched with the bank statement.",
                    direction=self.env._("payments") if outbound else self.env._("receipts"),
                    journal=journal.display_name,
                    number=self._deduction_label(),
                )
            )
        return account

    def _check_settlement_mode(self):
        for expenses in self:
            mode = expenses.settlement_mode
            if (
                mode == "company_card"
                and expenses.journal_id.currency_id
                and expenses.journal_id.currency_id != expenses.currency_id
            ):
                # cu cardul firmei, jurnalul de plată servește doar plății diurnei către angajat, în moneda
                # decontului (a cardului): un jurnal de plată în altă valută ar primi note în moneda greșită
                raise UserError(
                    self.env._(
                        "The expenses deduction %(number)s is paid with a company card in %(currency)s: the per diem "
                        "is paid from the payment journal %(journal)s, which is in %(journal_currency)s. Choose a "
                        "payment journal in %(currency)s or in the company currency.",
                        number=expenses._deduction_label(),
                        currency=expenses.currency_id.name,
                        journal=expenses.journal_id.display_name,
                        journal_currency=expenses.journal_id.currency_id.name,
                    )
                )
            # jurnalul cardului contează doar pe cardul firmei; pe numerar / virament e invizibil, deși
            # onchange-ul angajatului îl completează
            journals = expenses.journal_id | (
                expenses.card_journal_id if mode == "company_card" else self.env["account.journal"]
            )
            for journal in journals:
                # un jurnal în valută (cont 5314 / 5124) primește doar note în moneda lui
                if journal.currency_id and journal.currency_id != expenses.currency_id:
                    raise UserError(
                        self.env._(
                            "The journal %(journal)s is in %(journal_currency)s, but the expenses deduction "
                            "%(number)s is in %(currency)s.",
                            journal=journal.display_name,
                            journal_currency=journal.currency_id.name,
                            number=expenses._deduction_label(),
                            currency=expenses.currency_id.name,
                        )
                    )
            if mode == "cash" and expenses.journal_id.type != "cash":
                raise UserError(
                    self.env._(
                        "The expenses deduction %(number)s is settled in cash: choose a cash journal.",
                        number=expenses._deduction_label(),
                    )
                )
            if mode == "transfer" and expenses.journal_id.type not in ("bank", "credit"):
                raise UserError(
                    self.env._(
                        "The expenses deduction %(number)s is settled by bank transfer: choose a bank journal.",
                        number=expenses._deduction_label(),
                    )
                )
            if mode == "company_card":
                if expenses.card_journal_id.type not in ("bank", "credit"):
                    raise UserError(
                        self.env._(
                            "The expenses deduction %(number)s is paid with a company card: choose the company "
                            "card journal (a bank or credit card journal).",
                            number=expenses._deduction_label(),
                        )
                    )
                if expenses.advance:
                    raise UserError(
                        self.env._(
                            "The expenses deduction %(number)s is paid with a company card: it has no advance. "
                            "A cash withdrawal with the card is a separate deduction (Dr 542 = Cr 5121).",
                            number=expenses._deduction_label(),
                        )
                    )

    def _check_role(self, group_xmlid, action):
        """Verificare explicită de rol pentru acțiunile ireversibile/contabile: dreptul de scriere
        pe model (necesar oricărui utilizator din cele 3 grupuri) nu separă singur angajat de
        aprobator/contabil, fiindcă metodele de mai jos scriu pe același model. (tichet POPVAL-COS)
        Modul superuser (sudo/migrări/scripturi tehnice) ocolește verificarea, ca orice altă
        regulă de acces din Odoo."""
        if self.env.su:
            return
        if not self.env.user.has_group(group_xmlid):
            raise AccessError(self.env._("Nu aveți rolul necesar pentru a %s decontul de cheltuieli.") % (action,))

    # Câmpuri scrise doar de metodele de flux (validate_advance / validate_expenses /
    # invalidate_expenses / cancel_expenses), care verifică rolul și scriu în sudo.
    _WORKFLOW_FIELDS = ("state", "approved_by_id", "accounted_by_id", "move_id")
    # Stările în care decontul e închis: sumele și notele contabile nu se mai modifică prin write.
    _LOCKED_STATES = ("done", "cancel")

    def _get_locked_fields(self):
        """Câmpurile care intră în sume, linii sau note contabile și care nu se mai modifică pe un
        decont Finalizat/Anulat. Modulele care adaugă câmpuri cu efect contabil le adaugă aici."""
        return {
            "number",
            "company_id",
            "currency_id",
            "employee_id",
            "date_advance",
            "date_expense",
            "settlement_mode",
            "journal_id",
            "card_journal_id",
            "expense_journal_id",
            "journal_diem_id",
            "account_diem_id",
            "advance",
            "diem",
            "days",
            "expenses_line_ids",
            "voucher_ids",
            "payment_ids",
            "advance_type",
            "date_return",
            "art30_exception",
            "art30_exception_reason",
        }

    def _get_advance_locked_fields(self):
        """Câmpurile care au intrat în nota de avans (Dr 542 = Cr casă) postată la „Avans”: nu se mai
        modifică în starea Avans, altfel diferența de la decontare se calculează față de alt avans
        decât cel din registru (restituire fictivă, sold creditor pe 542)."""
        return {
            "advance",
            "settlement_mode",
            "journal_id",
            "card_journal_id",
            "expense_journal_id",
            "date_advance",
            "employee_id",
            "company_id",
            "currency_id",
            "art30_exception",
            "art30_exception_reason",
        }

    def _check_workflow_write(self, vals):
        """EXPENSES-001: starea și câmpurile de flux se schimbă doar prin metodele de flux, iar un
        decont Finalizat/Anulat nu își mai schimbă sumele, liniile sau notele. Superuserul (sudo,
        migrări, metodele de flux după verificarea rolului) nu este blocat."""
        if self.env.su:
            return

        def _changes(rec, fname):
            current = rec[fname]
            current = current.id if isinstance(current, models.BaseModel) else current
            return (current or False) != (vals[fname] or False)

        if any(_changes(rec, fname) for fname in self._WORKFLOW_FIELDS if fname in vals for rec in self):
            raise UserError(
                self.env._(
                    "The status of an expenses deduction is changed only with the workflow buttons "
                    "(Advance, Validate, Invalidate), not by a direct write."
                )
            )
        locked = self._get_locked_fields() & set(vals)
        if locked:
            closed = self.filtered(lambda rec: rec.state in self._LOCKED_STATES)
            if closed:
                raise UserError(
                    self.env._(
                        "The expenses deduction %(number)s is done or cancelled: its amounts, lines and "
                        "accounting data can no longer be changed. Invalidate it and validate it again.",
                        number=closed[0].number,
                    )
                )
        if self._get_advance_locked_fields() & set(vals):
            advanced = self.filtered(lambda rec: rec.state == "advance")
            if advanced:
                raise UserError(
                    self.env._(
                        "The advance of the expenses deduction %(number)s is already posted: the advance amount, "
                        "journals, advance date, employee and company can no longer be changed. To change the "
                        "advance, invalidate the deduction.",
                        number=advanced[0].number,
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            for vals in vals_list:
                if vals.get("state", "draft") != "draft" or any(
                    vals.get(fname) for fname in self._WORKFLOW_FIELDS if fname != "state"
                ):
                    raise UserError(
                        self.env._(
                            "An expenses deduction is created in the Draft status; the status is changed "
                            "only with the workflow buttons."
                        )
                    )
        return super().create(vals_list)

    def write(self, vals):
        self._check_workflow_write(vals)
        return super().write(vals)

    def unlink(self):
        self._check_role("deltatech_expenses.group_expenses_accounting", "șterge")
        for t in self:
            if t.state not in ("draft", "cancel"):
                raise UserError(self.env._("Cannot delete Expenses Deduction(s) which are already done."))
        return super().unlink()

    def invalidate_expenses(self):
        self._check_role("deltatech_expenses.group_expenses_accounting", "invalida")
        for expenses in self:
            if expenses.state != "done":
                raise UserError(
                    self.env._("Decontul %s nu poate fi invalidat: nu este în starea Finalizat.") % (expenses.number,)
                )
        # vezi validate_advance: contabilizarea (aici, anularea ei) rulează cu drepturi complete
        # odată ce rolul de Contabil a fost verificat mai sus. sudo() nu schimbă has_group, așa că
        # verificarea „checked” din accountant (enterprise) se ocolește explicit prin context.
        self = self.sudo().with_context(skip_account_review_check=True)
        moves = self.env["account.move"]
        for expenses in self:
            if expenses.move_id:
                moves |= expenses.move_id
            domain = [("expenses_deduction_id", "=", expenses.id)]
            moves |= self.env["account.move"].search(domain)

        # termenul semnalat se golește: avansul dat din nou primește iar activitate, chiar cu același termen
        self.write({"state": "draft", "move_id": False, "justify_reminder_deadline": False})
        if moves:
            # second, invalidate the move(s)
            moves.button_cancel()
            # delete the move this invoice was pointing to
            # Note that the corresponding move_lines and move_reconciles
            # will be automatically deleted too
            for move in moves:
                move.line_ids.remove_move_reconcile()
            moves.with_context(force_delete=True).unlink()

        # anulare plati inregistrate
        for expenses in self:
            expenses.voucher_ids.button_cancel()

            # expenses.payment_ids.cancel_voucher()
            # expenses.payment_ids.cancel()
            expenses.payment_ids.action_draft()
            expenses.payment_ids.action_cancel()
            # domain = [('voucher_id', 'in', expenses.payment_ids.ids)]
            # statement_lines = self.env['account.bank.statement.line'].search(domain)
            # if statement_lines:
            #     statement_lines.unlink()
            # expenses.payment_ids.write({"move_name": False, "state": "draft"})
            expenses.payment_ids.with_context(force_delete=True).unlink()
            expenses.voucher_ids.with_context(force_delete=True).unlink()

            # anulare postare chitante.

            # eliberăm liniile provenite din surse externe (ex. hr.expense, via
            # deltatech_expenses_hr_expense); liniile introduse manual rămân pentru re-validare.
            expenses._release_imported_lines()

        # todo: de facut cancel dupa expenses_line_ids
        # for expenses in self:
        #    expenses.line_ids.cancel_voucher()
        #    expenses.line_ids.action_cancel_draft()

        # statement_lines = self.env["account.bank.statement.line"].search([("expenses_deduction_id", "=", expenses.id)])
        # if statement_lines:
        #     statement_lines.unlink()

        return True

    def _release_imported_lines(self):
        """Hook de extensie: modulele care preiau cheltuieli din alte surse (ex. hr.expense, via
        deltatech_expenses_hr_expense) elimină aici, la invalidare, liniile provenite din acea sursă."""
        return

    def validate_advance(self):
        self._check_role("deltatech_expenses.group_expenses_approver", "aproba avansul pentru")
        for expenses in self:
            if expenses.no_payment_moves:
                raise UserError(
                    self.env._(
                        "The expense report %(number)s has no advance step: the journal %(journal)s records the "
                        "advance from the cash register or the bank statement on 542. Fill in the expenses and "
                        "validate the report.",
                        number=expenses._deduction_label(),
                        journal=expenses._settlement_journal().sudo().display_name,
                    )
                )
            if expenses.state != "draft":
                raise UserError(
                    self.env._(
                        "Decontul %s nu poate fi validat ca avans: nu mai este în starea Ciornă "
                        "(a fost deja validat sau invalidat)."
                    )
                    % (expenses.number,)
                )
        # Odată rolul verificat mai sus, contabilizarea propriu-zisă rulează cu drepturi complete:
        # un Aprobator nu trebuie să aibă și grupurile standard de Contabilitate/Jurnale doar ca
        # să poată apăsa acest buton (tichet POPVAL-COS, pct. 6).
        self = self.sudo()
        self._check_settlement_mode()
        for expenses in self:
            expenses._check_unjustified_advance()
            if not expenses.number or expenses.number == "/":
                sequence = self.env.ref("deltatech_expenses.sequence_expenses_deduction")
                name = sequence.next_by_id()
                expenses.write({"number": name})
            else:
                name = expenses.number

            if expenses.advance:
                account = expenses.expense_journal_id.default_account_id
                # statement = self.get_statement(expenses.date_advance)
                # values = {
                #     "amount": -expenses.advance,
                #     "date": expenses.date_advance,
                #     "partner_id": expenses.partner_id.id,
                #     "statement_id": statement.id,
                #     "journal_id": expenses.journal_id.id,
                #     "ref": expenses.number,
                #     "expenses_deduction_id": expenses.id,
                #     "payment_ref": "Avans",
                #     "counterpart_account_id": account.id,
                #     "backup_counterpart_account_id": account.id,
                # }
                # self.env["account.bank.statement.line"].with_context(counterpart_account_id=account.id).create(values)
                value = {
                    "journal_id": expenses.journal_id.id,
                    "date": expenses.date_advance,
                    "ref": expenses.number,
                    "expenses_deduction_id": expenses.id,
                }
                advance_balance = expenses._to_company_currency(expenses.advance, expenses.date_advance)
                value_lines = [
                    expenses._move_line_vals(
                        expenses.advance,
                        expenses.date_advance,
                        advance_balance,
                        partner_id=expenses.partner_id.id,
                        account_id=account.id,
                        name=self.env._("Avans"),
                    ),
                    expenses._move_line_vals(
                        -expenses.advance,
                        expenses.date_advance,
                        -advance_balance,
                        partner_id=expenses.partner_id.id,
                        account_id=expenses._get_liquidity_account(expenses.journal_id).id,
                        name=self.env._("Avans"),
                    ),
                ]
                value["line_ids"] = [(0, 0, x) for x in value_lines]
                move = self.env["account.move"].create(value)
                move._post()

            expenses.write({"state": "advance", "number": name, "approved_by_id": self.env.user.id})

    def _create_advance_settlement(
        self, expenses, partner, amount, date, ref, payable_account=None, balance=None, allocations=None
    ):
        """Notă de decontare a cheltuielii din avans: Dr cont furnizor (401, partenerul furnizor)
        = Cr 542 (partenerul angajatului — avansul rămâne închis pe cine l-a primit).

        Plătită cu cardul firmei, cheltuiala nu trece prin 542: Dr 401 = Cr 5125 (plăți în curs ale
        jurnalului cardului, partenerul furnizor), închis la importul extrasului cu 5125 = 5121.

        `amount` e în moneda decontului; `balance` (moneda companiei) se dă când trebuie să fie
        exact cel al datoriei decontate (linia furnizor a chitanței), altfel se calculează la cursul decontului.

        `allocations` (plată furnizor cu facturi alese): perechi (cont de datorii, sumă în moneda decontului).
        Nota are câte o linie Dr 401 pentru fiecare, în ordinea dată, plus una pentru restul nealocat,
        ca fiecare să se reconcilieze doar cu factura ei.

        În Odoo 19 nu se folosește `account.payment` pentru această operațiune: jurnalul de avans
        este de tip „general" (fără metode de plată), iar o plată pe casă ar dubla mișcarea de
        numerar (avansul a ieșit deja din casă). Nota se reconciliază cu chitanța de achiziție.
        """
        if not payable_account:
            payable_account = partner.with_company(expenses.company_id).property_account_payable_id
        if not payable_account:
            raise UserError(
                self.env._(
                    "Furnizorul %s nu are un cont de datorii (401) configurat; "
                    "completați 'Cont de plătit' pe partener înainte de decontare."
                )
                % (partner.display_name or "")
            )
        if expenses.settlement_mode == "company_card" and not expenses.no_payment_moves:
            credit_journal = expenses.card_journal_id
            credit_account = expenses._get_liquidity_account(credit_journal)
            credit_partner = partner
        else:
            credit_journal = expenses.expense_journal_id
            credit_account = expenses.expense_journal_id.default_account_id  # 542
            credit_partner = expenses.partner_id
        date = date or expenses.date_expense
        if balance is None:
            balance = expenses._to_company_currency(amount, date)
        debit_parts = list(allocations or [])
        rest = amount - sum(part for _account, part in debit_parts)
        if not debit_parts or not expenses.currency_id.is_zero(rest):
            debit_parts.append((payable_account, rest))
        debit_lines = []
        allocated_balance = 0.0
        for index, (account, part) in enumerate(debit_parts):
            # ultima linie ia diferența, ca suma în lei a liniilor 401 să fie exact `balance`
            if index == len(debit_parts) - 1:
                part_balance = balance - allocated_balance
            else:
                part_balance = expenses._to_company_currency(part, date)
                allocated_balance += part_balance
            debit_lines.append(
                (
                    0,
                    0,
                    expenses._move_line_vals(
                        part,
                        date,
                        part_balance,
                        partner_id=partner.id,
                        account_id=account.id,
                        name=expenses._settlement_label(),
                    ),
                )
            )
        move = self.env["account.move"].create(
            {
                "journal_id": credit_journal.id,
                "date": date,
                "ref": ref,
                "expenses_deduction_id": expenses.id,
                "line_ids": debit_lines
                + [
                    (
                        0,
                        0,
                        # partenerul angajatului, NU furnizorul: 542 trebuie să rămână analitic
                        # pe cine a primit avansul, altfel soldul analitic per partener e greșit
                        # deși contul se închide global (vezi tichet POPVAL-COS).
                        expenses._move_line_vals(
                            -amount,
                            date,
                            -balance,
                            partner_id=credit_partner.id,
                            account_id=credit_account.id,
                            name=expenses._settlement_label(),
                        ),
                    ),
                ],
            }
        )
        move._post()
        return move

    def _settle_supplier_payment(self, expenses, line, partner, ref):
        """Plată directă către furnizor din avans (fără chitanță): Dr 401 = Cr 542, cu firma furnizorului
        (commercial partner) pe 401, ca plata să apară ca disponibilă pe facturile lui.

        Cu facturi alese pe linie (allocation_ids): câte o linie 401 pentru fiecare factură, reconciliată
        doar cu ea; restul nealocat e un avans acordat furnizorului (vezi _reclassify_supplier_advance).
        Fără facturi alese: imputația legală a plății, întâi facturile cele mai vechi (vezi
        _reconcile_supplier_payment)."""
        partner = partner.commercial_partner_id
        line._check_allocations()
        bill_payables = [
            alloc.move_id.line_ids.filtered(
                lambda aml: aml.account_id.account_type == "liability_payable" and not aml.reconciled
            )
            for alloc in line.allocation_ids
        ]
        settle = self._create_advance_settlement(
            expenses,
            partner,
            line._supplier_payment_amount(),
            line.date,
            ref,
            allocations=[
                (payables[:1].account_id, alloc.amount)
                for alloc, payables in zip(line.allocation_ids, bill_payables, strict=True)
            ],
        )
        settle_payables = settle.line_ids.filtered(
            lambda aml: aml.account_id.account_type == "liability_payable"
        ).sorted("id")
        if not line.allocation_ids:
            self._reconcile_supplier_payment(settle_payables)
            return settle
        # liniile 401 sunt create în ordinea alocărilor; ultima, dacă e în plus, e restul nealocat
        for settle_payable, payables in zip(settle_payables, bill_payables, strict=False):
            (settle_payable | payables).reconcile()
        if len(settle_payables) > len(bill_payables):
            self._reclassify_supplier_advance(settle_payables[-1])
        return settle

    def _check_bill_allocations(self):
        """O factură alocată pe mai multe linii de plată ale decontului: totalul alocat nu depășește
        restul ei de plată (verificarea per linie nu vede celelalte linii)."""
        self.ensure_one()
        allocations = self.expenses_line_ids.allocation_ids
        for bill in allocations.move_id:
            bill_allocations = allocations.filtered(lambda alloc, bill=bill: alloc.move_id == bill)
            if len(bill_allocations) < 2:
                continue
            total = sum(bill_allocations.mapped("amount"))
            residual = bill_allocations[0]._bill_residual(self.date_expense)
            if self.currency_id.compare_amounts(total, residual) > 0:
                raise UserError(
                    self.env._(
                        "The bill %(bill)s is allocated on several lines for %(amount)s, more than its amount due "
                        "(%(residual)s).",
                        bill=bill.display_name,
                        amount=total,
                        residual=residual,
                    )
                )

    def _reconcile_supplier_payment(self, settle_payable):
        """Reconciliază linia de furnizor a unei plăți directe (supplier_payment) fără facturi alese cu
        datoriile deschise ale aceluiași furnizor pe același cont (ca o plată: stinge facturile existente,
        întâi pe cele mai vechi). Ce rămâne neacoperit de datorii deschise e un avans acordat
        furnizorului și se trece pe 4092 (vezi _reclassify_supplier_advance)."""
        settle_payable.ensure_one()
        open_lines = self.env["account.move.line"].search(
            [
                ("partner_id", "=", settle_payable.partner_id.id),
                ("account_id", "=", settle_payable.account_id.id),
                # restrâns la aceeași companie: fără acest filtru, o plată din avans putea stinge
                # o datorie a aceluiași furnizor înregistrată în altă companie (tichet POPVAL-COS).
                ("company_id", "=", settle_payable.company_id.id),
                ("parent_state", "=", "posted"),
                ("reconciled", "=", False),
                ("balance", "<", 0.0),  # datorii deschise (credit furnizor)
                ("id", "!=", settle_payable.id),
            ],
            order="date_maturity, date, id",  # întâi facturile cele mai vechi
        )
        if open_lines:
            (settle_payable | open_lines).reconcile()
        self._reclassify_supplier_advance(settle_payable)

    def _reclassify_supplier_advance(self, settle_payable):
        """Soldul debitor rămas pe 401 după o plată directă din avans este un avans acordat
        furnizorului: Dr 4092 = Cr 401, reconciliat cu plata. Conform funcțiunii conturilor
        (OMFP 1802/2014), 409 se debitează prin 401, nu direct prin 542. La primirea facturii,
        avansul se regularizează Dr 401 = Cr 4092. Fără cont 4092 în plan, soldul rămâne pe 401."""
        residual = settle_payable.amount_residual
        if settle_payable.company_currency_id.is_zero(residual) or residual < 0:
            return
        currency = settle_payable.currency_id
        residual_currency = settle_payable.amount_residual_currency
        account_409 = self.env["account.account"].search(
            [("code", "=like", "4092%"), ("company_ids", "in", settle_payable.company_id.id)], limit=1
        )
        if not account_409:
            return
        move = self.env["account.move"].create(
            {
                "journal_id": settle_payable.journal_id.id,
                "date": settle_payable.date,
                "ref": settle_payable.move_id.ref,
                "expenses_deduction_id": settle_payable.move_id.expenses_deduction_id.id,
                "line_ids": [
                    (
                        0,
                        0,
                        {
                            "partner_id": settle_payable.partner_id.id,
                            "account_id": account_409.id,
                            "name": self.env._("Avans furnizor"),
                            "currency_id": currency.id,
                            "amount_currency": residual_currency,
                            "balance": residual,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "partner_id": settle_payable.partner_id.id,
                            "account_id": settle_payable.account_id.id,
                            "name": self.env._("Avans furnizor"),
                            "currency_id": currency.id,
                            "amount_currency": -residual_currency,
                            "balance": -residual,
                        },
                    ),
                ],
            }
        )
        move._post()
        (settle_payable | move.line_ids.filtered(lambda aml: aml.account_id == settle_payable.account_id)).reconcile()

    def validate_expenses(self):
        # poate ar fi bine daca  bonurile fiscale de la acelasi furnizor sa fie unuite intr-o singura chitanta.

        self._check_role("deltatech_expenses.group_expenses_accounting", "finaliza (contabiliza)")
        for expenses in self:
            # fără note de plată decontul nu are pasul Avans: se validează direct din Ciornă
            allowed = ("draft", "advance") if expenses.no_payment_moves else ("advance",)
            if expenses.state not in allowed:
                raise UserError(
                    self.env._(
                        "Decontul %s nu poate fi validat: nu este în starea Avans "
                        "(a fost deja finalizat sau nu are un avans validat)."
                    )
                    % (expenses.number,)
                )
            if expenses.no_payment_moves and not expenses._account_542_matches_currency():
                raise UserError(
                    self.env._(
                        "The expense report %(number)s is in %(currency)s, but the account %(account)s of the "
                        "expense journal %(journal)s is not: choose an expense journal whose 542 account is in "
                        "%(currency)s (account currency set), so that the balance of the employee is revalued "
                        "monthly.",
                        number=expenses._deduction_label(),
                        currency=expenses.currency_id.name,
                        account=expenses.sudo().expense_journal_id.default_account_id.display_name,
                        journal=expenses.sudo().expense_journal_id.name,
                    )
                )
            if expenses.no_payment_moves and expenses.advance:
                raise UserError(
                    self.env._(
                        "The expense report %(number)s has an advance, but the journal %(journal)s records the "
                        "advances from the cash register or the bank statement on 542, not on the expense report. "
                        "Set the advance to zero.",
                        number=expenses._deduction_label(),
                        journal=expenses._settlement_journal().sudo().display_name,
                    )
                )

        # Odată rolul verificat mai sus, contabilizarea propriu-zisă rulează cu drepturi complete
        # (vezi validate_advance) — un Contabil nu trebuie să mai aibă și acces direct pe jurnale
        # doar ca să poată finaliza decontul (tichet POPVAL-COS, pct. 6).
        self = self.sudo()
        # jurnalele de plată contează doar când decontul face note de plată
        self.filtered(lambda expenses: not expenses.no_payment_moves)._check_settlement_mode()

        domain = [
            ("type", "=", "purchase"),
            ("company_id", "=", self.company_id.id),
        ]
        purchase_journal = self.env["account.journal"].search(domain, limit=1)
        partner_generic = self.company_id.generic_partner_id
        if not partner_generic:
            partner_generic = self.env.ref("deltatech_partner_generic.partner_generic", raise_if_not_found=False)

        for expenses in self:
            if not expenses.number or expenses.number == "/":
                # validat direct din Ciornă (fără note de plată): numărul se dă acum
                expenses.write({"number": self.env.ref("deltatech_expenses.sequence_expenses_deduction").next_by_id()})
            name = expenses.number
            expenses_vals = {"state": "done", "number": name, "accounted_by_id": self.env.user.id}
            expenses._check_bill_allocations()
            vouchers = self.env["account.move"]
            # liniile 542 de dinainte de decontare (avansul): pe ele le-a putut prinde o reevaluare lunară
            advance_lines = self.env["account.move.line"].search(
                [
                    ("move_id.expenses_deduction_id", "=", expenses.id),
                    ("account_id", "=", expenses.expense_journal_id.default_account_id.id),
                    ("parent_state", "=", "posted"),
                ]
            )

            # reconcile = self.env['account.full.reconcile'].create({'name':name})

            for line in expenses.expenses_line_ids:
                if line.type == "per_diem":
                    # diurna se contabilizează mai jos, într-o notă comună cu diurna din antet
                    continue
                partner_id = line.partner_id or partner_generic
                if not partner_id:
                    raise UserError(self.env._("You must select a supplier for all lines."))
                if line.type == "expenses":
                    # Chitanța recalculează taxa din price_unit (compute_all). Pentru taxe „TVA
                    # inclus în preț" trebuie trimis brutul (line.amount) — trimiterea netului
                    # (price_subtotal) ar extrage TVA a doua oară, subevaluând baza, TVA-ul
                    # deductibil și totalul documentului (tichet POPVAL-COS). Pentru taxe „pe
                    # deasupra" se trimite baza extrasă din brut (price_subtotal).
                    line_price_include = bool(line.tax_ids) and all(line.tax_ids.mapped("price_include"))
                    line_price_unit = line.amount if line_price_include else line.price_subtotal
                    voucher_value = {
                        "partner_id": partner_id.id,
                        "move_type": "in_receipt",
                        # "pay_now": "pay_now",
                        "invoice_date": line.date,
                        "date": line.date,
                        "ref": line.name,
                        "journal_id": purchase_journal.id,
                        # chitanța e în moneda decontului; Odoo o convertește la cursul din data ei
                        "currency_id": expenses.currency_id.id,
                        # "payment_journal_id": expenses.journal_payment_id.id,  # plata prin jurnalu de decont chelturili
                        "expenses_deduction_id": expenses.id,
                        # 'account_id': expenses.journal_payment_id.default_debit_account_id.id,  # 542
                        # "account_id": partner_id.property_account_receivable_id.id,
                        # aici trebuie sa fie contul din care se face plata furnizorului
                        "invoice_line_ids": [
                            (
                                0,
                                0,
                                {
                                    "name": line.name,
                                    "price_unit": line_price_unit,
                                    "tax_ids": [(6, 0, line.tax_ids.ids)],
                                    "account_id": line.expense_account_id.id,
                                    "analytic_distribution": line.analytic_distribution,
                                },
                            )
                        ],
                    }
                    voucher = self.env["account.move"].create(voucher_value)
                    line._sync_receipt_rounding(voucher)
                    vouchers |= voucher
                else:
                    # plată directă către furnizor din avans (fără chitanță): Dr 401 = Cr 542,
                    # reconciliată cu facturile alese pe linie sau, fără ele, cu cele mai vechi datorii
                    self._settle_supplier_payment(expenses, line, partner_id, name)

            vouchers.action_post()

            # Decontarea cheltuielilor: pentru fiecare chitanță, notă directă Dr 401 = Cr 542,
            # reconciliată cu linia furnizor a chitanței (închide datoria către furnizor din avans).
            for voucher in vouchers:
                for payable in voucher.line_ids.filtered(
                    lambda aml: aml.account_id.account_type == "liability_payable"
                ):
                    # aceleași sume (valută și lei) ca datoria chitanței, ca reconcilierea să o închidă complet
                    settle = self._create_advance_settlement(
                        expenses,
                        payable.partner_id,
                        -payable.amount_currency,
                        voucher.date,
                        name,
                        payable_account=payable.account_id,
                        balance=-payable.balance,
                    )
                    settle_payable = settle.line_ids.filtered(lambda aml: aml.account_id == payable.account_id)
                    (payable | settle_payable).reconcile()

            # payment_state se calculează automat de Odoo din reconciliere (chitanța e in_receipt,
            # deci intră în is_invoice(include_receipts=True)) — nu-l mai forțăm manual (runda 2,
            # tichet POPVAL-COS: scrierea directă a payment_state ocolea calculul standard).

            account_542 = expenses.expense_journal_id.default_account_id
            date_expense = expenses.date_expense or fields.Date.context_today(self)
            # fără note de plată, diferența se plătește / se restituie din casă sau bancă, reconciliat pe 542
            if expenses.difference and not expenses.no_payment_moves:
                # difference < 0: restituire (Dr casă / 5125 încasări în curs = Cr 542);
                # > 0: plată suplimentară (Dr 542 = Cr casă / 5125 plăți în curs)
                value_lines = [
                    expenses._move_line_vals(
                        expenses.difference,
                        date_expense,
                        partner_id=expenses.partner_id.id,
                        account_id=account_542.id,
                        name=self.env._("Diferență avans"),
                    ),
                    expenses._move_line_vals(
                        -expenses.difference,
                        date_expense,
                        partner_id=expenses.partner_id.id,
                        account_id=expenses._get_liquidity_account(
                            expenses.journal_id, outbound=expenses.difference > 0
                        ).id,
                        name=self.env._("Diferență avans"),
                    ),
                ]
                value = {
                    "journal_id": expenses.journal_id.id,
                    # restituirea/plata diferenței are loc la decontare, nu la acordarea avansului
                    "date": date_expense,
                    "ref": expenses.number,
                    "expenses_deduction_id": expenses.id,
                }

                value["line_ids"] = [(0, 0, x) for x in value_lines]
                move = self.env["account.move"].create(value)
                move._post()

            if expenses.total_diem:
                common = {
                    "name": self.env._("Diurnă"),
                    "partner_id": expenses.partner_id.id,
                    "date_maturity": date_expense,
                }
                # Dr 625 = Cr 542: diurna din antet și fiecare linie de tip „Diurnă”, într-o singură notă
                line_ids = []
                diem_lines = expenses.expenses_line_ids.filtered(lambda ln: ln.type == "per_diem")
                # diurna din antet e cea din „Total diurnă” (fără liniile de tip Diurnă), nu `days × diem`:
                # un modul care scoate o parte din diurnă din decont (ex. partea impozabilă plătită prin
                # salarii) o scade din `total_diem`, iar nota trebuie să rămână echilibrată cu 542
                header_diem = expenses.total_diem - sum(diem_lines.mapped("amount"))
                if header_diem:
                    line_ids.append(
                        (
                            0,
                            0,
                            expenses._move_line_vals(
                                header_diem,
                                date_expense,
                                account_id=expenses.account_diem_id.id,
                                **common,
                            ),
                        )
                    )
                for diem_line in diem_lines:
                    if not diem_line.expense_account_id:
                        raise UserError(
                            self.env._("Select an expense account for the per diem line %s.") % diem_line.name
                        )
                    line_ids.append(
                        (
                            0,
                            0,
                            expenses._move_line_vals(
                                diem_line.amount,
                                date_expense,
                                **dict(
                                    common,
                                    name=diem_line.name,
                                    account_id=diem_line.expense_account_id.id,
                                    analytic_distribution=diem_line.analytic_distribution,
                                ),
                            ),
                        )
                    )
                # contravaloarea creditului 542 = suma debitelor, ca nota să fie echilibrată la orice curs
                diem_balance = sum(vals["balance"] for _c, _i, vals in line_ids)
                line_ids.append(
                    (
                        0,
                        0,
                        expenses._move_line_vals(
                            -expenses.total_diem,
                            date_expense,
                            -diem_balance,
                            account_id=account_542.id,
                            **common,
                        ),
                    )
                )
                move = self.env["account.move"].create(
                    {
                        # "name": name or "/",
                        "journal_id": expenses.journal_diem_id.id,
                        "date": date_expense,
                        "ref": name or "",
                        "line_ids": line_ids,
                    }
                )
                expenses_vals["move_id"] = move.id
                move.action_post()

            expenses._close_542_exchange_difference(date_expense, expenses_vals.get("move_id"), advance_lines)

            expenses.write(expenses_vals)
            expenses._close_deadline_activity()

    def _get_542_revaluation_difference(self, advance_lines):
        """Diferența de curs deja înregistrată pe avans de reevaluarea lunară (`l10n_ro_currency_revaluation`,
        dacă e instalat). Nota reevaluării e pe cont și valută, fără legătură cu decontul, deci partea
        avansului se calculează din cursul ultimei reevaluări postate de la data avansului încoace. Ea a prins
        avansul încă deschis (decontarea se înregistrează abia acum), chiar dacă decontul e datat înaintea ei."""
        self.ensure_one()
        if not advance_lines or "l10n.ro.currency.revaluation" not in self.env:
            return 0.0
        reval_lines = self.env["l10n.ro.currency.revaluation.line"].search(
            [
                ("account_id", "=", advance_lines.account_id.id),
                ("currency_id", "=", self.currency_id.id),
                ("revaluation_id.company_id", "=", self.company_id.id),
                ("revaluation_id.state", "=", "posted"),
                ("revaluation_id.date", ">=", min(advance_lines.mapped("date"))),
            ]
        )
        if not reval_lines:
            return 0.0
        reval = max(reval_lines.revaluation_id, key=lambda r: r.date)
        lines = advance_lines.filtered(lambda line: line.date <= reval.date)
        revalued = self.currency_id._convert(
            sum(lines.mapped("amount_currency")),
            self.company_id.currency_id,
            self.company_id,
            reval._get_bnr_rate_date(),
        )
        return self.company_id.currency_id.round(revalued - sum(lines.mapped("balance")))

    def _close_542_exchange_difference(self, date, diem_move_id=False, advance_lines=None):
        """Decont în valută: avansul, cheltuielile, diurna și diferența sunt fiecare la cursul BNR din
        data lor (OMFP 1802/2014 pct. 319), deci 542 se închide în valută, dar poate rămâne un sold în
        lei. Acesta e diferența de curs la decontare (pct. 322, funcțiunea contului 542):
        Dr 665 = Cr 542 (nefavorabilă) sau Dr 542 = Cr 765 (favorabilă).
        Dacă avansul a fost reevaluat la final de lună, diferența se calculează față de valoarea
        reevaluată, nu față de cursul avansului."""
        self.ensure_one()
        company = self.company_id
        # fără note de plată, 542 nu se închide în decont: diferența de curs apare la reconcilierea cu casa / banca
        if not self.is_foreign_currency or self.no_payment_moves:
            return
        account_542 = self.expense_journal_id.default_account_id
        domain = [
            ("account_id", "=", account_542.id),
            ("parent_state", "=", "posted"),
            "|",
            ("move_id.expenses_deduction_id", "=", self.id),
            ("move_id", "=", diem_move_id or 0),
        ]
        lines_542 = self.env["account.move.line"].search(domain)
        residual = sum(lines_542.mapped("balance"))
        residual += self._get_542_revaluation_difference(advance_lines)
        residual = company.currency_id.round(residual)
        if company.currency_id.is_zero(residual):
            return
        if residual > 0:
            exchange_account = company.expense_currency_exchange_account_id
        else:
            exchange_account = company.income_currency_exchange_account_id
        if not exchange_account:
            raise UserError(
                self.env._(
                    "Set the gain and loss exchange rate accounts (765/665) in the accounting settings of "
                    "the company %(company)s, to close the exchange difference of the expenses deduction %(number)s.",
                    company=company.name,
                    number=self.number,
                )
            )
        common = {"partner_id": self.partner_id.id, "name": self.env._("Diferență de curs avans")}
        move = self.env["account.move"].create(
            {
                "journal_id": (company.currency_exchange_journal_id or self.expense_journal_id).id,
                "date": date,
                "ref": self.number,
                "expenses_deduction_id": self.id,
                "line_ids": [
                    (0, 0, self._move_line_vals(0.0, date, residual, account_id=exchange_account.id, **common)),
                    (0, 0, self._move_line_vals(0.0, date, -residual, account_id=account_542.id, **common)),
                ],
            }
        )
        move._post()
        return move

    # def get_statement(self, date):
    #     statement = self.env["account.bank.statement"].search(
    #         [("journal_id", "=", self.journal_id.id), ("date", "=", date)], limit=1
    #     )
    #     if not statement:
    #         vals = {
    #             "journal_id": self.journal_id.id,
    #             # "state": "open",
    #             "date": date,
    #         }
    #         statement = self.env["account.bank.statement"].create(vals)
    #
    #     # if statement.state != "open":
    #     #     raise UserError(
    #     #         _(
    #     #             "The cash statement of journal %s from date is not in open state, please open it \n"
    #     #             'to create the line in  it "%s".'
    #     #         )
    #     #         % (self.journal_id.name, date)
    #     #     )
    #     return statement

    def cancel_expenses(self):
        self._check_role("deltatech_expenses.group_expenses_accounting", "anula")
        for expenses in self:
            if expenses.state != "draft":
                # din Avans/Finalizat există note contabile postate: anularea le-ar lăsa în urmă
                raise UserError(
                    self.env._(
                        "The expenses deduction %(number)s cannot be cancelled: only a draft deduction can "
                        "be cancelled (an advanced or done one has journal entries).",
                        number=expenses.number,
                    )
                )
        self.sudo().write({"state": "cancel"})
        return True


class DeltatechExpensesDeductionLine(models.Model):
    _name = "deltatech.expenses.deduction.line"
    _inherit = "analytic.mixin"
    _description = "Expenses Deduction Line"

    @api.model
    def _default_expense_account(self):
        account_pool = self.env["account.account"]
        company_domain = [("company_ids", "in", self.env.company.id)]
        account = account_pool.search([("code", "=ilike", "623%")] + company_domain, limit=1)  # protocol
        if not account:
            account = account_pool.search([("account_type", "=", "expense")] + company_domain, limit=1)
        return account

    expenses_deduction_id = fields.Many2one("deltatech.expenses.deduction", string="Expenses Deduction", required=False)
    date = fields.Date("Date", index=True, copy=False, default=fields.Date.context_today)
    name = fields.Text(string="Reference", required=True)
    tax_ids = fields.Many2many(
        "account.tax", string="Tax", help="VAT on the receipt; the amount is always entered with VAT included."
    )

    type = fields.Selection(
        [("expenses", "Expenses"), ("supplier_payment", "Supplier Payment"), ("per_diem", "Per Diem")],
        default="expenses",
        help="Per Diem: no receipt, no VAT; on validation it is booked as Dr per diem account = Cr 542, "
        "with the employee as partner.",
    )

    # Suma de pe bon/factură, mereu cu TVA inclus, indiferent dacă taxa e configurată „inclusă
    # în preț" sau „pe deasupra" (taxele RO standard de achiziție sunt pe deasupra).
    amount = fields.Monetary(string="Total", help="Amount on the receipt, VAT included.")
    tax_amount = fields.Monetary(readonly=True, store=True, compute="_compute_subtotal")
    price_subtotal = fields.Monetary(readonly=True, store=True, compute="_compute_subtotal")  # valoare subtotal

    # todo: de scos required si de acompletat cu partner_generic in situatia in care nu se completeaza nimic
    partner_id = fields.Many2one("res.partner", string="Partner")
    # The line currency is always the currency of the deduction (company currency or the currency of
    # a foreign currency cash journal), never an independent value: line amounts are added to the
    # advance and posted in the same currency.
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        compute="_compute_currency_id",
        store=True,
        precompute=True,
    )

    # Cheltuială: contul de cheltuieli ales de contabil (implicit 6231). Plată furnizor: contul de datorii
    # al furnizorului (401), pe care se face nota Dr 401 = Cr 542 la validare.
    expense_account_id = fields.Many2one(
        "account.account",
        compute="_compute_expense_account_id",
        store=True,
        readonly=False,
        precompute=True,
        string="Default Expense Account",
    )

    state = fields.Selection(related="expenses_deduction_id.state")
    no_payment_moves = fields.Boolean(related="expenses_deduction_id.no_payment_moves")

    # facturile furnizorului stinse de o plată directă (tipul „Supplier Payment"); fără ele, plata
    # stinge întâi facturile cele mai vechi
    allocation_ids = fields.One2many(
        "deltatech.expenses.deduction.allocation", "line_id", string="Bills Paid", copy=False
    )
    allocated_amount = fields.Monetary(compute="_compute_allocated_amount", string="Allocated")

    def _supplier_payable_account(self):
        """Contul de datorii al furnizorului liniei (firma lui), în compania decontului."""
        self.ensure_one()
        company = self.expenses_deduction_id.company_id or self.env.company
        return self.partner_id.commercial_partner_id.with_company(company).property_account_payable_id

    @api.depends("type", "partner_id", "expenses_deduction_id.account_diem_id")
    def _compute_expense_account_id(self):
        for line in self:
            if line.type == "supplier_payment":
                line.expense_account_id = line._supplier_payable_account()
            elif line.type == "per_diem":
                # contul de diurnă al decontului (implicit 625)
                company = line.expenses_deduction_id.company_id or line.env.company
                line.expense_account_id = (
                    line.expenses_deduction_id.account_diem_id
                    or line.with_company(company).env["deltatech.expenses.deduction"]._default_account_diem()
                )
            elif not line.expense_account_id or line.expense_account_id.account_type == "liability_payable":
                # linie nouă sau revenită din „Plată furnizor": contul implicit de cheltuieli, al companiei decontului
                company = line.expenses_deduction_id.company_id or line.env.company
                line.expense_account_id = line.with_company(company)._default_expense_account()

    @api.onchange("type")
    def _onchange_type_clear_taxes(self):
        # o plată de furnizor stinge o factură care are deja TVA-ul înregistrat; diurna nu are TVA
        if self.type in ("supplier_payment", "per_diem"):
            self.tax_ids = False

    @api.depends("allocation_ids.amount")
    def _compute_allocated_amount(self):
        for line in self:
            line.allocated_amount = sum(line.allocation_ids.mapped("amount"))

    @api.constrains("type", "allocation_ids")
    def _check_allocation_type(self):
        for line in self:
            if line.allocation_ids and line.type != "supplier_payment":
                raise ValidationError(
                    self.env._(
                        "Only a supplier payment line can pay bills: line %(line)s is an expense.", line=line.name
                    )
                )

    def _supplier_payment_amount(self):
        """Suma plătită furnizorului (moneda decontului), cea din nota Dr 401 = Cr 542."""
        self.ensure_one()
        return self.tax_amount + self.price_subtotal

    def _check_allocations(self):
        """La validare: fiecare factură aleasă e a furnizorului liniei, postată și încă de plătit cu cel
        puțin suma alocată, iar alocările nu depășesc suma plătită."""
        self.ensure_one()
        currency = self.currency_id
        partner = self.partner_id.commercial_partner_id
        for alloc in self.allocation_ids:
            bill = alloc.move_id
            # domeniul câmpului e doar în view: o factură client sau o rambursare (prin RPC/import) e refuzată
            if (
                bill.move_type not in ("in_invoice", "in_receipt")
                or bill.commercial_partner_id != partner
                or bill.company_id != self.expenses_deduction_id.company_id
            ):
                raise UserError(
                    self.env._(
                        "The bill %(bill)s is not a bill of the supplier %(partner)s in this company.",
                        bill=bill.display_name,
                        partner=partner.display_name,
                    )
                )
            if bill.state != "posted" or currency.compare_amounts(alloc.amount, 0.0) <= 0:
                raise UserError(
                    self.env._(
                        "The bill %(bill)s must be posted and have a positive allocated amount.",
                        bill=bill.display_name,
                    )
                )
            residual = alloc._bill_residual(self.date)
            if currency.compare_amounts(alloc.amount, residual) > 0:
                raise UserError(
                    self.env._(
                        "The amount allocated to the bill %(bill)s (%(amount)s) is greater than its amount due "
                        "(%(residual)s).",
                        bill=bill.display_name,
                        amount=alloc.amount,
                        residual=residual,
                    )
                )
        if currency.compare_amounts(self.allocated_amount, self._supplier_payment_amount()) > 0:
            raise UserError(
                self.env._(
                    "The bills allocated on the line %(line)s (%(allocated)s) exceed the amount paid (%(amount)s).",
                    line=self.name,
                    allocated=self.allocated_amount,
                    amount=self._supplier_payment_amount(),
                )
            )

    def action_open_allocations(self):
        """Fereastra cu facturile plătite de linie (lista decontului e editabilă, fără formular)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Bills Paid"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "views": [(self.env.ref("deltatech_expenses.view_expenses_deduction_line_allocation_form").id, "form")],
            "target": "new",
        }

    @api.depends("expenses_deduction_id.currency_id", "expenses_deduction_id.company_id")
    def _compute_currency_id(self):
        for line in self:
            deduction = line.expenses_deduction_id
            line.currency_id = deduction.currency_id or (deduction.company_id or self.env.company).currency_id

    def _check_deduction_open(self, deductions):
        """EXPENSES-001: liniile unui decont Finalizat/Anulat nu se mai creează, modifică sau
        șterg (ar schimba totalurile față de chitanțele și notele deja postate)."""
        if self.env.su:
            return
        closed = deductions.filtered(lambda d: d.state in self.env["deltatech.expenses.deduction"]._LOCKED_STATES)
        if closed:
            raise UserError(
                self.env._(
                    "The expenses deduction %(number)s is done or cancelled: its lines can no longer "
                    "be changed. Invalidate it and validate it again.",
                    number=closed[0].number,
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        # the currency is derived from the deduction, a value sent by the caller is ignored
        for vals in vals_list:
            vals.pop("currency_id", None)
        deduction_ids = [vals["expenses_deduction_id"] for vals in vals_list if vals.get("expenses_deduction_id")]
        self._check_deduction_open(self.env["deltatech.expenses.deduction"].browse(deduction_ids))
        return super().create(vals_list)

    def write(self, vals):
        if "currency_id" in vals:
            vals = dict(vals)
            vals.pop("currency_id")
        deductions = self.mapped("expenses_deduction_id")
        if vals.get("expenses_deduction_id"):
            deductions |= self.env["deltatech.expenses.deduction"].browse(vals["expenses_deduction_id"])
        self._check_deduction_open(deductions)
        return super().write(vals)

    def unlink(self):
        self._check_deduction_open(self.mapped("expenses_deduction_id"))
        return super().unlink()

    @api.model
    def _get_company(self):
        return self.env.context.get("company_id", self.env.user.company_id.id)

    def _uses_receipt_rounding(self):
        self.ensure_one()
        tax = self.tax_ids
        return (
            self.type == "expenses"
            and len(tax) == 1
            and tax.amount_type == "percent"
            and tax.amount > 0
            and not tax.price_include
            and self.amount > 0
            and tax.invoice_repartition_line_ids.filtered(lambda line: line.repartition_type == "tax").mapped(
                "factor_percent"
            )
            == [100.0]
        )

    def _sync_receipt_rounding(self, voucher):
        self.ensure_one()
        if not self._uses_receipt_rounding():
            return
        currency = self.currency_id
        delta = currency.round(self.amount - voucher.amount_total)
        if currency.is_zero(delta):
            return
        totals = deepcopy(voucher.tax_totals or {})
        groups = [group for subtotal in totals.get("subtotals", []) for group in subtotal["tax_groups"]]
        if (
            abs(delta) > currency.rounding
            or len(groups) != 1
            or groups[0]["id"] != self.tax_ids.tax_group_id.id
            or currency.compare_amounts(voucher.amount_untaxed, self.price_subtotal)
        ):
            raise UserError(self.env._("The generated receipt does not match the gross amount of line %s.", self.name))
        # Use the native tax group inverse, just like a correction on an invoice in draft.
        groups[0]["tax_amount_currency"] = self.tax_amount
        voucher.tax_totals = totals
        if currency.compare_amounts(voucher.amount_total, self.amount):
            raise UserError(self.env._("The generated receipt does not match the gross amount of line %s.", self.name))

    @api.depends("amount", "tax_ids", "type")
    def _compute_subtotal(self):
        for expenses in self:
            tax_amount = 0.0
            price_subtotal = expenses.amount
            # plata furnizorului nu are TVA: factura plătită îl are deja înregistrat
            taxes = expenses.tax_ids if expenses.type == "expenses" else self.env["account.tax"]
            if taxes:
                price_unit = expenses.amount
                if not all(taxes.mapped("price_include")):
                    price_unit = expenses.currency_id.round(
                        taxes.with_context(force_price_include=True).compute_all(
                            expenses.amount, expenses.currency_id, quantity=1, partner=expenses.partner_id
                        )["total_excluded"]
                    )
                tax_info = taxes.compute_all(price_unit, expenses.currency_id, quantity=1, partner=expenses.partner_id)
                tax_amount += sum(t.get("amount", 0.0) for t in tax_info.get("taxes", False))
                price_subtotal = tax_info["total_excluded"]
                if expenses._uses_receipt_rounding():
                    tax_amount = expenses.currency_id.round(expenses.amount - price_subtotal)
            expenses.tax_amount = tax_amount
            expenses.price_subtotal = price_subtotal
