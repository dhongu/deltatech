# © 2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ProjectTask(models.Model):
    _inherit = "project.task"

    business_process_id = fields.Many2one(
        "business.process",
        string="Business Process",
        index="btree_not_null",
        ondelete="set null",
        copy=False,
        readonly=True,
        groups="deltatech_business_process.group_business_end_user",
    )
    business_process_step_id = fields.Many2one(
        "business.process.step",
        string="Process Step",
        index="btree_not_null",
        ondelete="set null",
        copy=False,
        readonly=True,
        groups="deltatech_business_process.group_business_end_user",
    )
