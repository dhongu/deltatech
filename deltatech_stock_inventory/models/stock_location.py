# ©  2015-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields, models


class StockLocation(models.Model):
    _inherit = "stock.location"

    restricted_stock = fields.Boolean(
        string="Restricted Stock",
        help="Quantities stored in this location (and its children) are shown as "
        "unavailable in the detailed kanban stock display and are excluded "
        "from the free stock.",
    )

    def _get_locking_inventories(self):
        """Map each location of ``self`` to the open inventories that lock it.

        An inventory locks its locations and their children; without locations, all the internal
        and transit locations of its company. Locations without a lock are not in the result.
        """
        # sudo: blocarea se aplică și utilizatorilor fără drepturi pe documentele de inventar
        inventories = (
            self.env["stock.inventory"]
            .sudo()
            .search([("state", "in", ("confirm", "counted")), ("lock_locations", "=", True)])
        )
        result = {}
        if not inventories:
            return result
        for location in self:
            location_sudo = location.sudo()
            path_ids = {int(location_id) for location_id in (location_sudo.parent_path or "").split("/") if location_id}
            locks = inventories.filtered(
                lambda inventory, loc=location_sudo, path_ids=path_ids: (
                    not path_ids.isdisjoint(inventory.location_ids.ids)
                    if inventory.location_ids
                    else loc.usage in ("internal", "transit") and loc.company_id == inventory.company_id
                )
            )
            if locks:
                result[location] = locks
        return result
