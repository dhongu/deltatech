# ©  2023-now Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.exceptions import UserError


class AccountAnalyticSplitTemplate(models.Model):
    _name = "account.analytic.split.template"
    _description = "Analytic split template"
    _order = "sequence, id"

    name = fields.Char(string="Name")
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(default=True)
    line_ids = fields.One2many("account.analytic.split.template.line", "split_template_id", string="Split lines")


class AccountAnalyticSplitTemplateLine(models.Model):
    _name = "account.analytic.split.template.line"
    _description = "Analytic split template line"
    _order = "sequence, id"

    split_template_id = fields.Many2one("account.analytic.split.template", ondelete="cascade")
    sequence = fields.Integer(string="Sequence", default=10)
    analytic_id = fields.Many2one("account.analytic.account")
    percent = fields.Integer(string="Percent %")


class AccountAnalyticSplit(models.Model):
    _name = "account.analytic.split"
    _description = "Analytic split"
    _order = "date DESC, id"

    name = fields.Char(string="Name")
    date = fields.Date(default=fields.Date.context_today)
    split_template_id = fields.Many2one("account.analytic.split.template")
    split_type = fields.Selection([("line", "Line"), ("amount", "Amount")], default="amount")
    state = fields.Selection([("draft", "Draft"), ("confirmed", "Confirmed")], default="draft")
    amount = fields.Float("Amount")
    line_to_split = fields.Many2one("account.analytic.line")
    line_ids = fields.One2many("account.analytic.split.line", "split_id", string="Split lines")

    def action_prepare_lines(self):
        self.ensure_one()
        self.check_template()
        if self.line_ids:
            self.line_ids.unlink()
        line_values = []
        if self.split_type == "line":
            self.amount = self.line_to_split.amount
        if not self.amount:
            raise UserError(self.env._("Amount must be non-zero"))
        for template_line in self.split_template_id.line_ids:
            value = {
                "split_id": self.id,
                "analytic_id": template_line.analytic_id.id,
                "amount": self.amount * template_line.percent / 100,
                "percent": template_line.percent,
            }
            line_values.append(value)
        lines = self.line_ids.create(line_values)
        return lines

    def check_template(self):
        if self.split_template_id:
            percent = 0.0
            for line in self.split_template_id.line_ids:
                percent += line.percent
            if percent != 100.00:
                raise UserError(self.env._("Invalid template. Sum of percents must be 100"))
        else:
            raise UserError(self.env._("You must select a split template"))

    def _check_can_confirm(self):
        """Checks done before anything is created or deleted: the Confirm button can be pressed
        before Compute, and RPC can call it again on a confirmed split."""
        self.ensure_one()
        if self.state != "draft":
            raise UserError(self.env._("The split %s is already confirmed.", self.display_name))
        if not self.line_ids:
            raise UserError(self.env._("There are no split lines. Use Compute before Confirm."))
        if self.split_type == "line" and not self.line_to_split.exists():
            raise UserError(self.env._("Select the analytic line to split."))
        if self.line_ids.analytic_line_id:
            raise UserError(self.env._("The split lines already have analytic entries."))
        expected = self.line_to_split.amount if self.split_type == "line" else self.amount
        currency = self.env.company.currency_id
        if currency.compare_amounts(sum(self.line_ids.mapped("amount")), expected):
            raise UserError(
                self.env._(
                    "The split lines total %(total)s, but %(expected)s must be split.",
                    total=currency.round(sum(self.line_ids.mapped("amount"))),
                    expected=expected,
                )
            )

    def action_create_analytic_lines(self):
        self._check_can_confirm()
        analytic_lines = self.env["account.analytic.line"]
        # The split name is optional, the name of an analytic item is not.
        names = [self.name]
        if self.split_type == "line":
            names.append(self.line_to_split.name)
        name = " | ".join(filter(None, names)) or "/"
        for line in self.line_ids:
            value = {
                "name": name,
                "account_id": line.analytic_id.id,
                "amount": line.amount,
                "date": self.date,
            }
            analytic_line = self.env["account.analytic.line"].create(value)
            analytic_lines += analytic_line
            line.write({"analytic_line_id": analytic_line.id})
        self.write({"state": "confirmed"})
        if self.split_type == "line":
            self.line_to_split.unlink()
        return analytic_lines

    def action_reset_split(self):
        self.ensure_one()
        if self.split_type == "line":
            raise UserError(self.env._("This operation is not permitted for this type of split (Line)"))
        self.line_ids.analytic_line_id.unlink()
        self.write({"state": "draft"})


class AccountAnalyticSplitLine(models.Model):
    _name = "account.analytic.split.line"
    _description = "Analytic split line"
    _order = "id"

    split_id = fields.Many2one("account.analytic.split")
    analytic_id = fields.Many2one("account.analytic.account")
    percent = fields.Integer(string="Percent %")
    amount = fields.Float("Amount")
    analytic_line_id = fields.Many2one("account.analytic.line")
