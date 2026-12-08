# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields, models


class FleetReport(models.Model):
    _inherit = "fleet.vehicle.cost.report"

    # 20.0: the standard report groups the service and contract costs by service
    # type (field `service_type`), which is what this module used to add with its
    # own SQL view and the `cost_type_id` column; the standard query is kept.
    cost_type = fields.Selection(
        selection_add=[("fuel", "Fuel")],
        default="service",
        ondelete={"fuel": "set default"},
    )

    # the standard view reads these tables directly: pending writes must be
    # flushed before searching it (fuel logs are vehicle services)
    _depends = {
        "fleet.vehicle": ["active", "company_id", "driver_id", "fuel_type", "model_id", "name"],
        "fleet.vehicle.model": ["vehicle_type"],
        "fleet.vehicle.log.services": ["active", "amount", "date_from", "service_type_id", "state", "vehicle_id"],
        "fleet.vehicle.log.contract": [
            "amount",
            "cost_frequency",
            "cost_generated",
            "cost_subtype_id",
            "date",
            "expiration_date",
            "start_date",
            "vehicle_id",
        ],
    }
