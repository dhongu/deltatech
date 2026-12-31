import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class DeltatechTcStationPrinter(models.Model):
    """A printer reported by Terrabit Connect at heartbeat.

    The lines mirror what the station sees, so nobody edits them in Odoo: they are written
    only by :meth:`_sync_from_heartbeat`. Feature modules read them to offer the printers of
    a station; ``uid`` is what the station expects in its print jobs.
    """

    _name = "deltatech.tc.station.printer"
    _description = "Terrabit Connect Station Printer"
    _order = "name, id"

    station_id = fields.Many2one("deltatech.tc.station", required=True, readonly=True, index=True, ondelete="cascade")
    name = fields.Char(required=True, readonly=True)
    uid = fields.Char(
        string="Agent identifier",
        required=True,
        readonly=True,
        help="How Terrabit Connect addresses the printer (sys:<name> or net:<host>:<port>).",
    )
    connection = fields.Selection(
        [("system", "Printer installed on the station"), ("network", "Network")],
        required=True,
        readonly=True,
    )
    zpl = fields.Boolean(string="Labels (ZPL)", readonly=True)
    pdf = fields.Boolean(string="Documents (PDF)", readonly=True)

    # The list comes from outside Odoo: bound what a station can make us store.
    _MAX_PRINTERS = 200
    _MAX_LENGTH = 255

    _station_uid_uniq = models.Constraint("unique(station_id, uid)", "A station reports each printer only once.")

    @api.model
    def _parse_uid(self, uid):
        """Split an agent identifier; ``None`` when it is not a valid one.

        Returns ``{"connection": "system", "system_name": ...}`` or
        ``{"connection": "network", "host": ..., "port": ...}``.
        """
        kind, _sep, address = uid.partition(":")
        if kind == "sys" and address.strip():
            return {"connection": "system", "system_name": address}
        if kind == "net":
            host, _sep, port = address.rpartition(":")
            if host and not any(c.isspace() for c in host) and port.isascii() and port.isdigit() and len(port) <= 5:
                port = int(port)
                if 1 <= port <= 65535:
                    return {"connection": "network", "host": host, "port": port}
        return None

    @api.model
    def _printer_vals(self, data):
        """Values for one reported printer, or ``None`` when the entry is not usable."""
        if not isinstance(data, dict):
            return None
        uid, name = data.get("uid"), data.get("name")
        for text in (uid, name):
            # `isprintable` also refuses NUL, which PostgreSQL can not store
            if not isinstance(text, str) or not text.strip() or len(text) > self._MAX_LENGTH or not text.isprintable():
                return None
        parsed = self._parse_uid(uid)
        if not parsed or data.get("type") != parsed["connection"]:
            return None
        if not isinstance(data.get("zpl"), bool) or not isinstance(data.get("pdf"), bool):
            return None
        return {
            "uid": uid,
            "name": name,
            "connection": parsed["connection"],
            "zpl": data["zpl"],
            "pdf": data["pdf"],
        }

    @api.model
    def _clean_reported(self, printers):
        """Validate the ``printers`` key of a heartbeat: ``{uid: vals}``.

        ``None`` means "nothing usable, keep the previous list"; an empty dict means the
        station has no printer.
        """
        if not isinstance(printers, list):
            return None
        result = {}
        for data in printers[: self._MAX_PRINTERS]:
            vals = self._printer_vals(data)
            if vals:
                result.setdefault(vals["uid"], vals)
        if len(result) != len(printers):
            _logger.warning(
                "Terrabit Connect: %s of the %s printers reported by a station were ignored",
                len(printers) - len(result),
                len(printers),
            )
        if printers and not result:
            return None
        return result

    def _differs_from(self, reported):
        """Whether the stored lines (``self``) differ from the validated list."""
        return {line.uid: line._reported_vals() for line in self} != reported

    def _reported_vals(self):
        self.ensure_one()
        return {field: self[field] for field in ("uid", "name", "connection", "zpl", "pdf")}

    @api.model
    def _sync_from_heartbeat(self, station, reported):
        """Make the lines of ``station`` match ``reported``, touching only what changed."""
        existing = {line.uid: line for line in station.printer_ids}
        station.printer_ids.filtered(lambda line: line.uid not in reported).unlink()
        to_create = []
        for uid, vals in reported.items():
            line = existing.get(uid)
            if not line:
                to_create.append(dict(vals, station_id=station.id))
            elif line._reported_vals() != vals:
                line.write(vals)
        self.create(to_create)
