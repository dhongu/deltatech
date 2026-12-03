# ©  2024 Terrabit
#              Dan Stoica <danila(@)terrabit(.)ro
# See README.rst file on addons root folder for license details


from odoo import fields, models
from odoo.exceptions import UserError


class LotChangeLocation(models.TransientModel):
    _name = "lot.change.location"
    _description = "Lot Change Location Wizard"
    _inherit = ["barcodes.barcode_events_mixin"]

    lot_id = fields.Many2one("stock.lot")
    rack_id = fields.Many2one("warehouse.location.rack")
    lot_scanned = fields.Boolean()

    def on_barcode_scanned(self, barcode):
        lot_id = self.env["stock.lot"].search([("name", "=", barcode)])
        if lot_id:
            if len(lot_id) > 1:
                raise UserError(
                    self.env._("Several lots/serials named %(barcode)s were found, scan another one", barcode=barcode)
                )
            # a new lot needs its own rack scan: never reuse the rack picked for the previous lot
            self.lot_id = lot_id
            self.rack_id = False
            self.lot_scanned = True
        else:
            if self.lot_scanned:
                # search for location
                rack_id = self.env["warehouse.location.rack"].search([("barcode", "=", barcode)])
                if len(rack_id) > 1:
                    raise UserError(
                        self.env._(
                            "Several locations with barcode %(barcode)s were found, fix the duplicate", barcode=barcode
                        )
                    )
                if not rack_id:
                    raise UserError(self.env._("Location %(barcode)s not found", barcode=barcode))
                else:
                    self.rack_id = rack_id
            else:
                # error, lot not found
                raise UserError(self.env._("Lot/serial %(barcode)s not found", barcode=barcode))

    def do_change(self):
        if not (self.lot_id and self.rack_id):
            raise UserError(self.env._("Scan a lot and a rack before applying"))
        values = {
            "loc_storehouse_id": self.rack_id.section_id.shelf_id.zone_id.storehouse_id.id,
            "loc_zone_id": self.rack_id.section_id.shelf_id.zone_id.id,
            "loc_shelf_id": self.rack_id.section_id.shelf_id.id,
            "loc_section_id": self.rack_id.section_id.id,
            "loc_rack_id": self.rack_id.id,
        }
        self.lot_id.write(values)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": self.env._(
                    "Lot %(lot)s moved to %(rack)s", lot=self.lot_id.name, rack=self.rack_id.display_name
                ),
                "next": self._reopen_action(),
            },
        }

    def reset(self):
        self.rack_id = False
        self.lot_id = False
        self.lot_scanned = False
        return self._reopen_action()

    def _reopen_action(self):
        # the dialog closes after a button; reopen a fresh wizard for the next scan
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "view_mode": "form",
            "target": "new",
            "name": self.env._("Change Lot Location"),
        }
