# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from collections import defaultdict

from odoo import api, fields, models
from odoo.modules.module import get_module_icon
from odoo.tools import SQL

HISTORY_SIZE = 50


class RecentRecord(models.Model):
    _name = "deltatech.recent.record"
    _description = "Recently Opened Record"
    _order = "last_visit desc, id desc"
    _log_access = False

    user_id = fields.Many2one("res.users", required=True, ondelete="cascade")
    res_model = fields.Char("Document Model", required=True)
    res_id = fields.Many2oneReference("Document", model_field="res_model", required=True)
    last_visit = fields.Datetime(required=True)
    pin_date = fields.Datetime(help="Set while the record is pinned; pinned records are never trimmed")

    _user_record_uniq = models.UniqueIndex("(user_id, res_model, res_id)")

    @api.model
    def record_visit(self, res_model, res_id):
        """Put a record at the top of the current user's history.

        :return: False when the record cannot be remembered (wizard, no access, deleted)
        """
        model = self.env.get(res_model)
        if model is None or model._transient or model._abstract or not isinstance(res_id, int):
            return False
        record = model.browse(res_id).exists()
        if not record or not record.has_access("read"):
            return False
        # Upsert: the same record can be opened in two tabs at the same moment
        self.env.cr.execute(
            SQL(
                """
                INSERT INTO deltatech_recent_record (user_id, res_model, res_id, last_visit)
                     VALUES (%s, %s, %s, clock_timestamp() AT TIME ZONE 'UTC')
                ON CONFLICT (user_id, res_model, res_id)
                  DO UPDATE SET last_visit = EXCLUDED.last_visit
                """,
                self.env.uid,
                res_model,
                res_id,
            )
        )
        self.invalidate_model()
        self.search(self._own_domain() + [("pin_date", "=", False)], offset=HISTORY_SIZE).unlink()
        return True

    @api.model
    def get_recent(self):
        """History of the current user, newest first, limited to the records they can read."""
        rows = self.search(self._own_domain())
        ids_by_model = defaultdict(list)
        for row in rows:
            ids_by_model[row.res_model].append(row.res_id)

        info = {}
        gone = set()
        for res_model, res_ids in ids_by_model.items():
            model = self.env.get(res_model)
            if model is None:  # the module was uninstalled
                gone.update((res_model, res_id) for res_id in res_ids)
                continue
            existing = model.browse(res_ids).exists()
            gone.update((res_model, res_id) for res_id in set(res_ids) - set(existing.ids))
            readable = existing._filtered_access("read")
            if not readable:
                continue
            model_name = self.env["ir.model"]._get(res_model).name
            icon = get_module_icon(model._original_module)
            has_avatar = "avatar_128" in model._fields
            for record in readable:
                info[res_model, record.id] = {
                    "name": record.display_name or model_name,
                    "model_name": model_name,
                    "image": f"/web/image/{res_model}/{record.id}/avatar_128" if has_avatar else icon,
                    "is_avatar": has_avatar,
                }

        rows.filtered(lambda row: (row.res_model, row.res_id) in gone).unlink()
        return [
            {
                "id": row.id,
                "res_model": row.res_model,
                "res_id": row.res_id,
                "last_visit": fields.Datetime.to_string(row.last_visit),
                "pin_date": fields.Datetime.to_string(row.pin_date) if row.pin_date else False,
                **info[row.res_model, row.res_id],
            }
            for row in rows.exists()
            if (row.res_model, row.res_id) in info
        ]

    def toggle_pin(self):
        for row in self:
            row.pin_date = False if row.pin_date else fields.Datetime.now()

    @api.model
    def clear_history(self):
        """Forget everything except the pinned records."""
        self.search(self._own_domain() + [("pin_date", "=", False)]).unlink()

    @api.model
    def _own_domain(self):
        # The record rule does not apply to the superuser
        return [("user_id", "=", self.env.uid)]
