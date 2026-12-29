# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ResUsers(models.Model):
    _inherit = "res.users"

    def _init_store_data(self, store):
        res = super()._init_store_data(store)
        if self.env.user.has_group("deltatech_mail_routing.group_mail_routing_user"):
            store.add_global_values(canMoveMessages=True)
        return res
