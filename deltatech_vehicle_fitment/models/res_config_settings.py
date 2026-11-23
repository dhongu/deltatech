# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import fields, models

from .ir_module_module import RO_TERM_PARAM


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    vehicle_ro_term = fields.Selection(
        [("utilaj", "Utilaj (machines)"), ("vehicul", "Vehicul (cars, vans)")],
        string="Romanian Term for Vehicles",
        default="utilaj",
        config_parameter=RO_TERM_PARAM,
        help="The word the Romanian interface of the vehicle modules uses: utilaj for agricultural "
        "machines, vehicul for a car parts shop.",
    )

    def set_values(self):
        old_term = self.env["ir.module.module"]._vehicle_ro_term()
        res = super().set_values()
        if self.vehicle_ro_term != old_term:
            self.env["ir.module.module"]._apply_vehicle_ro_term(self.vehicle_ro_term or "utilaj")
        return res
