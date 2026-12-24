# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
from odoo import api, fields, models

MAX_FROZEN_COLUMNS = 5


class GridTablePreference(models.Model):
    """The grid mode and the frozen columns chosen by a user on a list view."""

    _name = "deltatech.grid.table.preference"
    _description = "Grid Table Preference"

    user_id = fields.Many2one(
        "res.users", required=True, index=True, ondelete="cascade", default=lambda self: self.env.user
    )
    view_key = fields.Char(required=True, help="The model and the list view: `model,view_id`.")
    grid_enabled = fields.Boolean()
    frozen_columns = fields.Integer()

    _user_view_key_uniq = models.Constraint(
        "UNIQUE(user_id, view_key)", "There is already a preference of this user for this view."
    )

    @api.model
    def _sanitize_values(self, values):
        result = {}
        if "grid_enabled" in values:
            result["grid_enabled"] = bool(values["grid_enabled"])
        if "frozen_columns" in values:
            result["frozen_columns"] = min(max(int(values["frozen_columns"] or 0), 0), MAX_FROZEN_COLUMNS)
        return result

    @api.model
    def get_grid_preference(self, view_key):
        """The preference of the current user for the view, or False when there is none."""
        pref = self.search([("user_id", "=", self.env.uid), ("view_key", "=", view_key)], limit=1)
        if not pref:
            return False
        return {"grid_enabled": pref.grid_enabled, "frozen_columns": pref.frozen_columns}

    @api.model
    def set_grid_preference(self, view_key, values):
        """Saves the preference of the current user for the view; only the given keys change."""
        vals = self._sanitize_values(values or {})
        pref = self.search([("user_id", "=", self.env.uid), ("view_key", "=", view_key)], limit=1)
        if pref:
            pref.write(vals)
        else:
            pref = self.create({"user_id": self.env.uid, "view_key": view_key, **vals})
        return {"grid_enabled": pref.grid_enabled, "frozen_columns": pref.frozen_columns}
