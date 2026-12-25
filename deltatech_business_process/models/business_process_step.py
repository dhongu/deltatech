# ©  2023 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError

from ..tools.display_name import code_display_name


class BusinessProcessStep(models.Model):
    _name = "business.process.step"
    _description = "Business process step"
    _rec_names_search = ("name", "code")
    _order = "sequence, code, id"

    name = fields.Char(
        string="Name",
        required=True,
    )
    code = fields.Char(
        string="Code",
    )

    state = fields.Selection(related="process_id.state", copy=False, store=True)

    description = fields.Text(
        string="Description",
    )
    process_id = fields.Many2one(
        string="Process",
        comodel_name="business.process",
        required=True,
        ondelete="cascade",
    )
    area_id = fields.Many2one(related="process_id.area_id", store=True)
    sequence = fields.Integer(
        string="Sequence",
        required=True,
        default=10,
    )

    responsible_id = fields.Many2one(
        string="Responsible Step",
        domain="['|', ('parent_id', '!=', False), ('is_company', '=', False)]",
        comodel_name="res.partner",
    )

    development_ids = fields.Many2many(
        string="Developments",
        comodel_name="business.development",
        relation="business_development_step_rel",
        column1="step_id",
        column2="development_id",
    )

    transaction_id = fields.Many2one(
        string="Transaction",
        comodel_name="business.transaction",
    )
    transaction_type = fields.Selection(related="transaction_id.transaction_type")
    role_id = fields.Many2one(
        string="Role",
        comodel_name="business.role",
    )

    details = fields.Html()

    company_id = fields.Many2one(
        "res.company", string="Company", related="process_id.company_id", store=True, readonly=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("code", False):
                vals["code"] = self.env["ir.sequence"].next_by_code(self._name)
        return super().create(vals_list)

    @api.model
    def _find_for_import(self, steps, code=None, name=None, test_name=None):
        """Resolve the step referenced by an imported test evaluation.

        ``steps`` are the candidate steps of the imported process. The stable
        ``code`` wins; the ``name`` is only a fallback for exports made before
        ``step_code`` was written. Step names are not unique within a process,
        so an ambiguous name raises instead of silently picking the first step.
        """
        if code:
            step = steps.filtered(lambda s: s.code == code)
            if step:
                return step[0]
        if not name:
            return self.browse()
        matches = steps.filtered(lambda s: s.name == name)
        if len(matches) > 1:
            process = matches[0].process_id
            raise UserError(
                self.env._(
                    "Process %(process)s has %(count)s steps named '%(step)s', and the evaluation in test "
                    "'%(test)s' does not say which one it belongs to (missing step code). "
                    "Re-export the process with the current module version, or rename the steps "
                    "so that their names are unique, then import again.",
                    process=process.code or process.name,
                    count=len(matches),
                    step=name,
                    test=test_name or "",
                )
            )
        return matches

    @api.depends("code", "name", "process_id.code")
    @api.depends_context("formatted_display_name")
    def _compute_display_name(self):
        for step in self:
            step.display_name = code_display_name(step, step.process_id.code)
