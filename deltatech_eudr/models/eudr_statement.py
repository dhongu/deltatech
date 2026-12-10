# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .eudr_hs_code import SUPPLEMENTARY_UNITS
from .traces_client import TracesClient, TracesError

REFERENCE_MAX = 14
VERIFICATION_MIN = 5
VERIFICATION_MAX = 35


# TRACES results that make a statement unusable for placing goods on the market.
TRACES_PROBLEM_RESULTS = ("NON_EXISTENT", "EXISTING_NON_USABLE")


class EudrStatement(models.Model):
    _name = "eudr.statement"
    _check_company_auto = True
    _description = "EUDR due diligence statement"
    _inherit = ["mail.thread"]
    _order = "id desc"
    _rec_names_search = ("reference", "verification", "internal_reference")

    reference = fields.Char(string="Reference number", tracking=True, copy=False, index=True)
    verification = fields.Char(string="Verification number", tracking=True, copy=False)
    internal_reference = fields.Char(copy=False)
    statement_type = fields.Selection(
        [("dds", "Due diligence statement"), ("sd", "Simplified declaration")],
        string="Type",
        required=True,
        default="dds",
    )
    source = fields.Selection(
        [("received", "Received from supplier"), ("own", "Filed by us")],
        required=True,
        default="received",
        tracking=True,
    )
    activity = fields.Selection(
        [("import", "Import"), ("export", "Export"), ("domestic", "Domestic")],
        default="domestic",
    )
    state = fields.Selection(
        [("draft", "To be filed"), ("filed", "Filed")],
        required=True,
        default="filed",
        tracking=True,
    )
    partner_id = fields.Many2one("res.partner", string="Supplier", tracking=True, check_company=True)
    hs_code_id = fields.Many2one("eudr.hs.code", string="HS heading")
    species_common = fields.Char(string="Species (common name)")
    species_scientific = fields.Char(string="Species (scientific name)")
    net_mass_kg = fields.Float(string="Net mass (kg)")
    supplementary_qty = fields.Float(string="Quantity in supplementary unit", digits=(16, 3))
    supplementary_unit = fields.Selection(SUPPLEMENTARY_UNITS)
    production_place_ids = fields.Many2many(
        "eudr.production.place",
        "eudr_statement_production_place_rel",
        "statement_id",
        "place_id",
        string="Production places",
        check_company=True,
    )
    lot_ids = fields.Many2many(
        "stock.lot", "eudr_lot_statement_rel", "statement_id", "lot_id", string="Lots", check_company=True
    )
    picking_id = fields.Many2one("stock.picking", string="Created from", readonly=True, copy=False, check_company=True)
    verify_result = fields.Selection(
        [
            ("EXISTING_USABLE", "Usable"),
            ("EXISTING_NON_USABLE", "Not usable"),
            ("NON_EXISTENT", "Not found"),
        ],
        string="TRACES check",
        readonly=True,
        copy=False,
        tracking=True,
    )
    verify_status = fields.Char(string="TRACES status", readonly=True, copy=False)
    verify_date = fields.Datetime(string="Checked on", readonly=True, copy=False)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    active = fields.Boolean(default=True)

    @api.depends("reference", "internal_reference")
    def _compute_display_name(self):
        for statement in self:
            if statement.reference:
                statement.display_name = statement.reference
            else:
                statement.display_name = self.env._("Draft statement %s", statement.internal_reference or "")

    def _eudr_print_label(self):
        self.ensure_one()
        if self.verification:
            return f"{self.reference} / {self.verification}"
        return self.reference or ""

    @api.constrains("reference", "verification", "state", "source")
    def _check_numbers(self):
        for statement in self:
            reference = statement.reference or ""
            verification = statement.verification or ""
            if len(reference) > REFERENCE_MAX:
                raise ValidationError(self.env._("The reference number has at most %s characters.", REFERENCE_MAX))
            if verification and not VERIFICATION_MIN <= len(verification) <= VERIFICATION_MAX:
                raise ValidationError(
                    self.env._(
                        "The verification number has between %(min)s and %(max)s characters.",
                        min=VERIFICATION_MIN,
                        max=VERIFICATION_MAX,
                    )
                )
            if statement.state == "filed" and not reference:
                raise ValidationError(self.env._("A filed statement needs its reference number."))

    def action_mark_filed(self):
        for statement in self:
            if not statement.reference:
                raise UserError(self.env._("Enter the reference and verification numbers returned by TRACES first."))
        self.write({"state": "filed"})

    def action_verify_traces(self):
        for statement in self:
            if not statement.reference or not statement.verification:
                raise UserError(
                    self.env._(
                        "Statement %s needs both the reference and the verification number.", statement.display_name
                    )
                )
            # credentials are restricted to settings administrators
            company = statement.company_id.sudo()
            if not (company.eudr_traces_username and company.eudr_traces_auth_key and company.eudr_traces_client_id):
                raise UserError(
                    self.env._(
                        "TRACES credentials are missing for %s. "
                        "Set them in Inventory > Configuration > Settings > EUDR.",
                        company.name,
                    )
                )
            client = TracesClient(
                environment=company.eudr_traces_environment,
                username=company.eudr_traces_username,
                auth_key=company.eudr_traces_auth_key,
                client_id=company.eudr_traces_client_id,
            )
            try:
                result = client.verify_declaration(statement.reference, statement.verification)
            except TracesError as e:
                raise UserError(self.env._("TRACES: %s", str(e))) from e
            known_results = dict(self._fields["verify_result"]._description_selection(self.env))
            if result["result"] not in known_results:
                raise UserError(
                    self.env._("TRACES returned an unexpected result for %(statement)s: %(result)s")
                    % {"statement": statement.display_name, "result": result["result"]}
                )
            statement.write(
                {
                    "verify_result": result["result"],
                    "verify_status": result.get("status") or False,
                    "verify_date": fields.Datetime.now(),
                }
            )
        return True

    @api.ondelete(at_uninstall=False)
    def _unlink_except_used(self):
        for statement in self:
            if statement.lot_ids or statement.state == "filed" and statement.picking_id.state == "done":
                raise UserError(
                    self.env._(
                        "Statement %s is linked to stock movements and must be kept for 5 years. Archive it instead.",
                        statement.display_name,
                    )
                )
