# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import datetime

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval


class BusinessTransactionEventRule(models.Model):
    """How a business transaction is recognised in the history of an Odoo document.

    One rule produces events ``(source record, date)``; the link path maps each source record
    to the case record(s) of the process (e.g. a delivery to its sales order).
    """

    _name = "business.transaction.event.rule"
    _description = "Business Transaction Event Rule"
    _order = "transaction_id, sequence, id"

    transaction_id = fields.Many2one("business.transaction", required=True, ondelete="cascade", index=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    model_id = fields.Many2one(
        "ir.model",
        string="Source Model",
        required=True,
        ondelete="cascade",
        help="Model of the document whose history produces the event (e.g. Transfer).",
    )
    model = fields.Char(related="model_id.model", string="Source Model Name")
    rule_type = fields.Selection(
        [
            ("create", "Record created"),
            ("tracking", "Tracked field changed"),
            ("date", "Date field"),
        ],
        required=True,
        default="create",
    )
    field_id = fields.Many2one(
        "ir.model.fields",
        string="Field",
        ondelete="cascade",
        domain="[('model_id', '=', model_id)]",
        help="Tracked field (for 'Tracked field changed') or date field (for 'Date field').",
    )
    new_value = fields.Char(
        help="Comma separated values the tracked field must change to. Selection: technical values "
        "(e.g. sale); many2one / integer: ids; empty = any change.",
    )
    domain = fields.Char(default="[]", help="Only source records matching this domain produce events.")
    link_path = fields.Char(
        string="Link to Case",
        help="Field path from the source record to the case record (e.g. sale_id or "
        "invoice_line_ids.sale_line_ids.order_id). Empty when the source record is the case.",
    )
    case_model_id = fields.Many2one(
        "ir.model",
        string="Case Model",
        compute="_compute_case_model_id",
        store=True,
        ondelete="cascade",
        help="Model reached by the link path; the rule is used only by processes on this case model.",
    )
    test_count = fields.Integer(string="Test Events", readonly=True)
    test_message = fields.Char(readonly=True)

    @api.depends("model_id", "link_path")
    def _compute_case_model_id(self):
        for rule in self:
            model_name = rule._resolve_case_model_name()
            rule.case_model_id = self.env["ir.model"]._get(model_name) if model_name else False

    def _resolve_case_model_name(self):
        """Walk the link path from the source model; return the target model name or False."""
        self.ensure_one()
        if not self.model_id or self.model_id.model not in self.env:
            return False
        model_name = self.model_id.model
        for part in (self.link_path or "").split("."):
            part = part.strip()
            if not part:
                continue
            field = self.env[model_name]._fields.get(part)
            if not field or not field.relational:
                return False
            model_name = field.comodel_name
        return model_name

    @api.constrains("model_id", "link_path", "rule_type", "field_id")
    def _check_rule(self):
        for rule in self:
            if rule.link_path and not rule._resolve_case_model_name():
                raise ValidationError(
                    self.env._(
                        "Link path '%(path)s' is not a relational path on %(model)s.",
                        path=rule.link_path,
                        model=rule.model_id.model,
                    )
                )
            if rule.rule_type in ("tracking", "date") and not rule.field_id:
                raise ValidationError(self.env._("Rule '%s' needs a field.", rule.transaction_id.display_name))
            if rule.rule_type == "date" and rule.field_id.ttype not in ("date", "datetime"):
                raise ValidationError(self.env._("A 'Date field' rule needs a date or datetime field."))
            if rule.field_id and rule.field_id.model_id != rule.model_id:
                raise ValidationError(self.env._("The field must belong to the source model."))

    # ------------------------------------------------------------------
    # Event collection
    # ------------------------------------------------------------------
    def _source_model(self):
        return self.env[self.model_id.model].sudo().with_context(active_test=False)

    def _eval_domain(self):
        return list(safe_eval(self.domain or "[]"))

    def _is_field_tracked(self):
        self.ensure_one()
        if self.rule_type != "tracking" or self.model_id.model not in self.env:
            return True
        field = self.env[self.model_id.model]._fields.get(self.field_id.name)
        return bool(field and getattr(field, "tracking", False))

    def _wanted_values(self):
        return [v.strip() for v in (self.new_value or "").split(",") if v.strip()]

    def _selection_labels(self, wanted):
        """Labels of the wanted selection values in every active language.

        Tracking stores the *label* of a selection value, in the language of the user who made
        the change; matching against all active languages keeps the rule language-independent.
        """
        labels = set(wanted)
        Model = self.env[self.model_id.model]
        for lang, _name in self.env["res.lang"].get_installed():
            info = Model.with_context(lang=lang).fields_get([self.field_id.name], ["selection"])
            selection = dict(info.get(self.field_id.name, {}).get("selection") or [])
            labels.update(selection[v] for v in wanted if v in selection)
        return labels

    def _tracking_matcher(self):
        wanted = self._wanted_values()
        if not wanted:
            return lambda track: True
        ttype = self.field_id.ttype
        if ttype in ("many2one", "integer", "boolean"):
            wanted_ints = set()
            for value in wanted:
                if value.lower() in ("true", "false"):
                    wanted_ints.add(1 if value.lower() == "true" else 0)
                elif value.lstrip("-").isdigit():
                    wanted_ints.add(int(value))
            return lambda track: track.new_value_integer in wanted_ints
        if ttype == "selection":
            labels = self._selection_labels(wanted)
            return lambda track: (track.new_value_char or "") in labels
        wanted_set = set(wanted)
        return lambda track: (track.new_value_char or "") in wanted_set

    def _collect_events(self, watermark_message_id=0, watermark_date=False):
        """Return a list of ``(source_res_id, datetime)`` produced by this rule.

        Incremental runs only look at messages after ``watermark_message_id`` and at records
        created / written after ``watermark_date``.
        """
        self.ensure_one()
        if self.model_id.model not in self.env:
            return []
        Model = self._source_model()
        domain = self._eval_domain()
        if self.rule_type == "create":
            if watermark_date:
                domain = domain + [("create_date", ">=", watermark_date)]
            return [(row["id"], row["create_date"]) for row in Model.search_read(domain, ["create_date"])]
        if self.rule_type == "date":
            fname = self.field_id.name
            domain = domain + [(fname, "!=", False)]
            if watermark_date:
                domain = domain + [("write_date", ">=", watermark_date)]
            result = []
            for row in Model.search_read(domain, [fname]):
                value = row[fname]
                if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
                    value = datetime.datetime.combine(value, datetime.time.min)
                result.append((row["id"], value))
            return result
        # tracking
        track_domain = [
            ("field_id", "=", self.field_id.id),
            ("mail_message_id.model", "=", self.model_id.model),
        ]
        if watermark_message_id:
            track_domain.append(("mail_message_id", ">", watermark_message_id))
        tracks = self.env["mail.tracking.value"].sudo().search(track_domain, order="id")
        matcher = self._tracking_matcher()
        tracks = tracks.filtered(matcher)
        res_ids = set(tracks.mail_message_id.mapped("res_id"))
        if self._eval_domain():
            res_ids = set(Model.search(self._eval_domain() + [("id", "in", list(res_ids))]).ids)
        else:
            res_ids = set(Model.browse(list(res_ids)).exists().ids)
        return [
            (track.mail_message_id.res_id, track.mail_message_id.date)
            for track in tracks
            if track.mail_message_id.res_id in res_ids
        ]

    def _link_cases(self, source_ids):
        """Map each source id to the list of case record ids it belongs to."""
        self.ensure_one()
        if not self.link_path:
            return {sid: [sid] for sid in source_ids}
        records = self._source_model().browse(list(set(source_ids))).exists()
        return {rec.id: rec.mapped(self.link_path.strip()).ids for rec in records}

    def action_test_rule(self):
        for rule in self:
            events = rule._collect_events()
            rule.test_count = len(events)
            if not rule._is_field_tracked():
                rule.test_message = self.env._("Field %s is not tracked: no history, no events.", rule.field_id.name)
            else:
                rule.test_message = False
        return True
