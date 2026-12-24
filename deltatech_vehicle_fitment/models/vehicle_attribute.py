# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from odoo import api, fields, models


class VehicleAttribute(models.Model):
    _name = "vehicle.attribute"
    _description = "Vehicle Attribute"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True, help="e.g. Engine, Body type, Seats")
    sequence = fields.Integer(default=10)
    value_ids = fields.One2many("vehicle.attribute.value", "attribute_id", string="Values", copy=True)

    _name_uniq = models.Constraint("unique(name)", "The vehicle attribute must be unique.")


class VehicleAttributeValue(models.Model):
    _name = "vehicle.attribute.value"
    _description = "Vehicle Attribute Value"
    _order = "attribute_id, sequence, name"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    attribute_id = fields.Many2one("vehicle.attribute", required=True, ondelete="cascade", index=True)

    _value_uniq = models.Constraint("unique(attribute_id, name)", "The value must be unique per attribute.")

    @api.depends("name", "attribute_id.name")
    def _compute_display_name(self):
        for value in self:
            value.display_name = f"{value.attribute_id.name}: {value.name}"
