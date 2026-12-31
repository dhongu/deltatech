# ©  2023 Deltatech
# See README.rst file on addons root folder for license details

from datetime import date

from odoo import api, fields, models

from ..tools.display_name import code_display_name


class BusinessDevelopment(models.Model):
    _name = "business.development"
    _description = "Business Development"
    _rec_names_search = ("name", "code")
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Name", required=True)
    code = fields.Char(string="Code")
    description = fields.Text(string="Description")
    area_id = fields.Many2one(string="Business area", comodel_name="business.area", required=True)
    type_id = fields.Many2one(string="Type", comodel_name="business.development.type", required=True)

    project_id = fields.Many2one(string="Project", comodel_name="business.project")
    approved = fields.Selection(
        [
            ("draft", "Draft"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("pending", "Pending"),
            ("awaiting_approval", "Awaiting Approval"),
        ],
        string="Approved",
        default="draft",
        tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("specification", "Specification"),
            ("development", "Development"),
            ("test", "Test"),
            ("production", "Production"),
        ],
        string="State",
        default="draft",
        tracking=True,
    )

    responsible_id = fields.Many2one(
        string="Consultant",
        domain="['|', ('parent_id', '!=', False), ('is_company', '=', False)]",
        comodel_name="res.partner",
    )
    date_start_fs = fields.Date(string="Start FS", help="Start date functional specification")
    date_end_fs = fields.Date(string="End FS", help="End date functional specification")
    completion_fs = fields.Float(
        string="Completion FS",
        help="Completion of functional specification",
        aggregator="avg",
    )
    effort_fs = fields.Float(string="Effort FS", help="Effort for functional specification")

    developer_id = fields.Many2one(
        string="Developer",
        domain="['|', ('parent_id', '!=', False), ('is_company', '=', False)]",
        comodel_name="res.partner",
    )
    date_start_dev = fields.Date(help="Start date development")
    date_end_dev = fields.Date(help="End date development")
    completion_dev = fields.Float(
        help="Completion development",
        aggregator="avg",
    )
    effort_dev = fields.Float(string="Effort Dev", help="Effort for development")

    tester_id = fields.Many2one(
        string="Tester",
        domain="['|', ('parent_id', '!=', False), ('is_company', '=', False)]",
        comodel_name="res.partner",
    )
    date_start_test = fields.Date(help="Start date test")
    date_end_test = fields.Date(help="End date test")
    completion_test = fields.Float(
        help="Completion test",
        aggregator="avg",
    )
    effort_test = fields.Float(string="Effort Test", help="Effort for test")

    customer_id = fields.Many2one(string="Customer", comodel_name="res.partner")

    development_duration = fields.Float(string="Development duration")
    note = fields.Html(string="Note")

    company_id = fields.Many2one(
        "res.company", string="Company", related="project_id.company_id", store=True, readonly=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("code", False):
                vals["code"] = self.env["ir.sequence"].next_by_code(self._name)

        return super().create(vals_list)

    def write(self, vals):
        result = super().write(vals)
        if vals.get("approved") == "approved":
            approved = self.filtered(lambda d: d.project_id.project_manager_id)
            if approved:
                today = date.today().strftime("%Y-%m-%d")
                template = self.env.ref("deltatech_business_process.email_template_development_approved")
                for development in approved:
                    development.sudo().message_post(body=self.env._("Date of approval: {today}", today=today))
                    template.send_mail(development.id, force_send=True)

        return result

    @api.depends("code", "name")
    @api.depends_context("formatted_display_name")
    def _compute_display_name(self):
        for development in self:
            development.display_name = code_display_name(development)
