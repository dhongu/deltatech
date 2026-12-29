# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ResUsers(models.Model):
    _inherit = "res.users"

    def _store_init_global_fields(self, res):
        result = super()._store_init_global_fields(res)
        res.attr("canMoveMessages", self.has_group("deltatech_mail_routing.group_mail_routing_user"))
        return result
