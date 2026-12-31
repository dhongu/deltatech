# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import fields, models


class VehicleType(models.Model):
    _name = "vehicle.type"
    _description = "Vehicle Type"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _name_uniq = models.Constraint("unique(name)", "The vehicle type must be unique.")
