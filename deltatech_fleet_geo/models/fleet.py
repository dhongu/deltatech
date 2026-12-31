# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import fields, models


class FleetVehicleLocation(models.Model):
    _inherit = "fleet.vehicle.location"

    lat = fields.Float("Latitude", digits=(9, 6), aggregator=None)
    lng = fields.Float("Longitude", digits=(9, 6), aggregator=None)
    speed = fields.Float("Speed (km/h)", aggregator=None)


class FleetLocation(models.Model):
    _inherit = "fleet.location"
    "Pozitia unei locatii si afisare pozitie pe Google Maps"

    lat = fields.Float("Latitude", digits=(9, 6), aggregator=None)
    lng = fields.Float("Longitude", digits=(9, 6), aggregator=None)
    radius = fields.Float("Radius", default=1.0)  # raza in km sau metri


class FleetRoute(models.Model):
    _inherit = "fleet.route"

    from_lat = fields.Float(related="from_loc_id.lat", digits=(9, 6), string="Latitude from")
    from_lng = fields.Float(related="from_loc_id.lng", digits=(9, 6), string="Longitude from")
    to_lat = fields.Float(related="to_loc_id.lat", digits=(9, 6), string="Latitude to")
    to_lng = fields.Float(related="to_loc_id.lng", digits=(9, 6), string="Longitude to")


class FleetVehicle(models.Model):
    _inherit = "fleet.vehicle"

    def action_get_location(self):
        """Ask the GPS connectors for the current position of the vehicles and keep it in
        *Vehicle Location*: one row per vehicle, updated on each call."""
        updated = self._gps_update_locations()
        if not updated:
            message = self.env._(
                "No GPS connector gave a position for %(vehicles)s.", vehicles=", ".join(self.mapped("display_name"))
            )
            kind = "warning"
        else:
            message = self.env._("Position updated for %(count)s vehicle(s).", count=len(updated))
            kind = "success"
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"message": message, "type": kind, "next": {"type": "ir.actions.client", "tag": "soft_reload"}},
        }

    def _gps_current_positions(self):
        """Current (last known) position of the vehicles, from the GPS connectors.

        Hook for the GPS connectors: each one overrides it, answers for the vehicles it tracks
        (one call for all of them when the platform allows it) and calls ``super()``.

        :return: ``{vehicle id: (lat, lng, datetime UTC naive, speed km/h)}``; empty without connector.
        """
        return {}

    def _gps_update_locations(self):
        """Write the current positions in *Vehicle Location*, keeping only the last one per vehicle.

        :return: the vehicles whose position was updated
        """
        positions = self._gps_current_positions()
        # the fleet users may create, change and delete vehicle locations: no sudo needed
        Location = self.env["fleet.vehicle.location"]
        existing = {}
        for location in Location.search([("vehicle_id", "in", self.ids)], order="date desc, id desc"):
            existing[location.vehicle_id.id] = existing.get(location.vehicle_id.id, Location) | location
        updated = self.browse()
        for vehicle in self:
            position = positions.get(vehicle.id)
            if not position:
                continue
            lat, lng, moment, speed = position
            values = {"vehicle_id": vehicle.id, "lat": lat, "lng": lng, "date": moment, "speed": speed or 0.0}
            locations = existing.get(vehicle.id)
            if locations:
                locations[0].write(values)
                # older rows (from before the last position was kept alone) are removed
                locations[1:].unlink()
            else:
                Location.create(values)
            updated |= vehicle
        return updated

    def _gps_positions(self, date_from, date_to):
        """Positions of the vehicle between two UTC datetimes.

        Hook for the GPS connectors: each one overrides it for the vehicles it tracks
        and calls ``super()`` for the others.

        :return: list of ``(lat, lng, datetime UTC naive, speed km/h)`` sorted by time;
            empty when no connector supplies positions for the vehicle.
        """
        self.ensure_one()
        return []
