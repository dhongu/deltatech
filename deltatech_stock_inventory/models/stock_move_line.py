# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, models
from odoo.exceptions import UserError


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    # Câmpurile care, schimbate pe o linie deja efectuată, mută din nou cantități între locații
    _inventory_lock_fields = (
        "quantity",
        "product_uom_id",
        "location_id",
        "location_dest_id",
        "lot_id",
        "package_id",
        "result_package_id",
        "owner_id",
    )

    def _check_inventory_lock(self, extra_locations=None):
        """Refuse the lines that move stock in or out of a location locked by an open inventory.

        The locks are read once for the whole recordset, not once per line.
        """
        # with_prefetch: liniile vin din mai multe mișcări și s-ar citi altfel una câte una
        lines = self.with_prefetch().filtered("product_id.is_storable")
        if not lines:
            return
        locations = lines.location_id | lines.location_dest_id
        if extra_locations:
            locations |= extra_locations
        locks = locations._get_locking_inventories()
        if not locks:
            return
        errors = {}
        for line in lines:
            own_inventory = line.move_id.inventory_id
            line_locations = line.location_id | line.location_dest_id
            if extra_locations:
                line_locations |= extra_locations
            for location in line_locations:
                for inventory in locks.get(location, ()):
                    if not own_inventory._shares_lock_with(inventory):
                        errors[(location, inventory)] = self.env._(
                            "Location %(location)s is locked by the inventory %(inventory)s, which is in progress.",
                            location=location.sudo().display_name,
                            inventory=inventory.name,
                        )
        if errors:
            raise UserError(
                "\n".join(errors.values())
                + "\n\n"
                + self.env._("Products can be moved in or out of it after the inventory is validated or cancelled.")
            )

    def _action_done(self):
        # liniile cu cantitate 0 nu mișcă stoc; standardul le șterge
        self.filtered("quantity")._check_inventory_lock()
        return super()._action_done()

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # o linie adăugată pe o mișcare efectuată modifică stocul imediat, fără _action_done
        lines.filtered(lambda line: line.state == "done")._check_inventory_lock()
        return lines

    def write(self, vals):
        keys = [key for key in self._inventory_lock_fields if key in vals]
        if keys:
            done_lines = self.filtered(
                lambda line: line.state == "done"
                and any(line._fields[key].convert_to_write(line[key], line) != vals[key] for key in keys)
            )
            if done_lines:
                location_ids = [vals[key] for key in ("location_id", "location_dest_id") if vals.get(key)]
                done_lines._check_inventory_lock(self.env["stock.location"].browse(location_ids))
        return super().write(vals)
