# ©  2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


import logging

from odoo import models
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        for picking in self:
            warehouse = picking.picking_type_id.warehouse_id
            if self.env.user not in warehouse.user_ids and warehouse.user_ids:
                msg = self.env._(
                    "User %(user_name)s does not have access to warehouse %(warehouse_name)s",
                    user_name=self.env.user.name,
                    warehouse_name=warehouse.name,
                )
                raise AccessError(msg)
        return super().button_validate()
