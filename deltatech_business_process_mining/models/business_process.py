# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import logging
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.modules import module as odoo_module
from odoo.tools import SQL
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)

BATCH_SIZE = 500
TOP_DEVIATIONS = 20
TOP_BREACHED = 50
DEVIATION_FIELDS = ("dev_skipped", "dev_wrong_order", "dev_rework", "dev_unexpected_end")


class BusinessProcess(models.Model):
    _inherit = "business.process"

    case_model_id = fields.Many2one(
        "ir.model",
        string="Case Model",
        ondelete="set null",
        help="Process mining: one record of this model is one case (e.g. Sales Order for Order to Cash).",
    )
    case_domain = fields.Char(default="[]", help="Only records matching this domain become cases.")
    end_transaction_ids = fields.Many2many(
        "business.transaction",
        "business_process_mining_end_rel",
        "process_id",
        "transaction_id",
        string="End Activities",
        help="A case whose last event is one of these activities is closed.",
    )
    mining_step_ids = fields.One2many(
        "business.process.step", "process_id", string="Reference Flow", help="Steps used as reference flow."
    )
    attribute_ids = fields.One2many("business.process.attribute", "process_id", string="Attributes")
    sla_ids = fields.One2many("business.process.sla", "process_id", string="SLAs")
    mining_auto_update = fields.Boolean(
        string="Hourly Incremental Update", help="The hourly scheduled action adds the new events of this process."
    )
    mining_watermark_message_id = fields.Integer(
        string="Watermark Message", readonly=True, help="Last chatter message read by the extraction."
    )
    mining_watermark_date = fields.Datetime(string="Watermark Date", readonly=True)
    mining_last_extraction = fields.Datetime(string="Last Extraction Date", readonly=True)
    mining_log = fields.Text(string="Extraction Log", readonly=True)
    mining_case_count = fields.Integer(string="Cases", compute="_compute_mining_counts")
    mining_variant_count = fields.Integer(string="Variants", compute="_compute_mining_counts")
    mining_event_count = fields.Integer(string="Events", compute="_compute_mining_counts")

    def _compute_mining_counts(self):
        def _counts(model):
            groups = self.env[model]._read_group([("process_id", "in", self.ids)], ["process_id"], ["__count"])
            return {process.id: count for process, count in groups}

        cases = _counts("business.process.case")
        variants = _counts("business.process.variant")
        events = _counts("business.process.event")
        for process in self:
            process.mining_case_count = cases.get(process.id, 0)
            process.mining_variant_count = variants.get(process.id, 0)
            process.mining_event_count = events.get(process.id, 0)

    # ------------------------------------------------------------------
    # Configuration helpers
    # ------------------------------------------------------------------
    def _mining_rules(self):
        """Active event rules of the reference-flow transactions that target the case model."""
        self.ensure_one()
        transactions = self.step_ids.transaction_id | self.end_transaction_ids
        transactions |= self.sla_ids.from_transaction_id | self.sla_ids.to_transaction_id
        return transactions.event_rule_ids.filtered(lambda r: r.case_model_id == self.case_model_id)

    def _mining_reference(self):
        """Reference flow as a list of stages; a stage groups parallel steps.

        Returns ``(stages, stage_of)``: each stage is ``{"trans": set, "optional": set}`` and
        ``stage_of`` maps a transaction id to the index of its first stage.
        """
        self.ensure_one()
        stages = []
        last_group = None
        for step in self.step_ids.sorted(lambda s: (s.sequence, s.id)):
            trans = step.transaction_id
            if not trans:
                continue
            group = (step.mining_parallel_group or "").strip()
            if group and stages and last_group == group:
                stage = stages[-1]
            else:
                stage = {"trans": set(), "optional": set()}
                stages.append(stage)
            stage["trans"].add(trans.id)
            if step.mining_optional:
                stage["optional"].add(trans.id)
            last_group = group or None
        stage_of = {}
        for index, stage in enumerate(stages):
            for trans_id in stage["trans"]:
                stage_of.setdefault(trans_id, index)
        return stages, stage_of

    def _check_mining_manager(self):
        """The mining actions run as superuser (they delete and rebuild data): admins only."""
        if not self.env.user.has_group("deltatech_business_process.group_business_process_manager"):
            raise AccessError(
                self.env._("Only a Business Admin can extract, update, test or reset process mining data.")
            )

    def _check_mining_config(self):
        for process in self:
            if not process.case_model_id:
                raise UserError(self.env._("Set the case model of process %s.", process.display_name))
            if not process._mining_rules():
                raise UserError(
                    self.env._(
                        "Process %s has no event rule: add rules on the transactions of its steps "
                        "that link to the case model.",
                        process.display_name,
                    )
                )

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def action_mining_test_rules(self):
        """Count the events each rule would produce and show them in the rule list."""
        self._check_mining_manager()
        self._check_mining_config()
        rules = self.env["business.transaction.event.rule"]
        for process in self:
            rules |= process._mining_rules()
        rules.action_test_rule()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "deltatech_business_process_mining.action_business_transaction_event_rule"
        )
        action["name"] = self.env._("Test Rules")
        action["domain"] = [("id", "in", rules.ids)]
        return action

    def action_mining_extract(self):
        self._check_mining_manager()
        self._check_mining_config()
        for process in self:
            process._mining_extract(full=True)
        return True

    def action_mining_update(self):
        self._check_mining_manager()
        self._check_mining_config()
        for process in self:
            process._mining_extract(full=False)
        return True

    def action_mining_reset(self):
        self._check_mining_manager()
        for process in self:
            process._mining_reset()
        return True

    def action_mining_open_explorer(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("deltatech_business_process_mining.action_mining_explorer")
        action["context"] = {"default_process_id": self.id}
        return action

    def _mining_action(self, xmlid):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(xmlid)
        action["domain"] = [("process_id", "=", self.id)]
        action["context"] = {"default_process_id": self.id}
        return action

    def action_mining_view_cases(self):
        return self._mining_action("deltatech_business_process_mining.action_business_process_case")

    def action_mining_view_variants(self):
        return self._mining_action("deltatech_business_process_mining.action_business_process_variant")

    def action_mining_view_events(self):
        return self._mining_action("deltatech_business_process_mining.action_business_process_event")

    @api.model
    def _cron_mining_update(self):
        # No savepoint: the extraction commits after each batch, which would release it.
        # On error the open batch is rolled back and the failure is logged on the process.
        for process in self.search([("mining_auto_update", "=", True), ("case_model_id", "!=", False)]):
            try:
                process.with_context(mining_commit=True)._mining_extract(full=False)
            except Exception as exc:  # pylint: disable=broad-except
                _logger.exception("Process mining update failed for %s", process.display_name)
                if odoo_module.current_test:
                    raise
                self.env.cr.rollback()
                process.mining_log = self.env._("Update failed: %s", exc)
                self.env.cr.commit()  # pylint: disable=invalid-commit

    # ------------------------------------------------------------------
    # Extraction
    # ------------------------------------------------------------------
    def _mining_reset(self):
        self.ensure_one()
        self.env["business.process.case"].sudo().search([("process_id", "=", self.id)]).unlink()
        self.env["business.process.variant"].sudo().search([("process_id", "=", self.id)]).unlink()
        self.sudo().write(
            {
                "mining_watermark_message_id": 0,
                "mining_watermark_date": False,
                "mining_last_extraction": False,
                "mining_log": False,
            }
        )

    def _mining_commit(self):
        if self.env.context.get("mining_commit") and not odoo_module.current_test:
            self.env.cr.commit()  # pylint: disable=invalid-commit

    def _mining_extract(self, full=True):
        """Build cases and events of the process (full rebuild or incremental)."""
        self.ensure_one()
        process = self.sudo()
        if full:
            process._mining_reset()
        # Watermark date = transaction start minus a safety margin: a concurrent transaction that
        # started earlier and commits later stamps older create/write dates. Re-reading the margin
        # is harmless, events are idempotent.
        start = self.env.cr.now().replace(microsecond=0)
        watermark_next = start - timedelta(hours=1)
        # Same margin for the chatter: the next run re-reads the messages created in the last hour,
        # so a message committed late by a concurrent transaction (with a lower id) is not lost.
        last_message = (
            self.env["mail.message"].sudo().search([("create_date", "<", watermark_next)], order="id desc", limit=1).id
            or 0
        )
        watermark_message = 0 if full else process.mining_watermark_message_id
        watermark_date = False if full else process.mining_watermark_date

        case_model = process.case_model_id.model
        Case = self.env["business.process.case"].sudo()
        Event = self.env["business.process.event"].sudo()

        # 1. events produced by the rules: (rule, source_id, case_res_id, date)
        pending = []
        unlinked = 0
        date_rule_sources = {}
        for rule in process._mining_rules():
            events = rule._collect_events(watermark_message, watermark_date)
            links = rule._link_cases([sid for sid, _date in events])
            for source_id, date in events:
                if not date:
                    continue
                targets = links.get(source_id) or []
                if not targets:
                    unlinked += 1
                    continue
                for target in targets:
                    pending.append((rule, source_id, target, date))
                if rule.rule_type == "date":
                    date_rule_sources.setdefault(rule.id, set()).add(source_id)

        # 2. keep only targets matching the case domain
        target_ids = list({p[2] for p in pending})
        valid = set()
        CaseRecords = self.env[case_model].sudo().with_context(active_test=False)
        case_domain = list(safe_eval(process.case_domain or "[]"))
        for offset in range(0, len(target_ids), 5000):
            chunk = target_ids[offset : offset + 5000]
            valid.update(CaseRecords.search(case_domain + [("id", "in", chunk)]).ids)
        pending = [p for p in pending if p[2] in valid]

        # 3. cases
        cases = {c.res_id: c for c in Case.search([("process_id", "=", process.id), ("res_id", "in", list(valid))])}
        missing = valid - set(cases)
        if missing:
            new_cases = Case.create([{"process_id": process.id, "res_id": res_id} for res_id in sorted(missing)])
            cases.update({c.res_id: c for c in new_cases})

        # 4. events, idempotent; a date rule replaces the previous event of the same source
        #    when its date changed
        touched = set()
        if date_rule_sources and not full:
            new_keys = {(cases[p[2]].id, p[0].id, p[1], p[3]) for p in pending if p[0].rule_type == "date"}
            for rule_id, source_ids in date_rule_sources.items():
                old = Event.search(
                    [
                        ("process_id", "=", process.id),
                        ("rule_id", "=", rule_id),
                        ("source_res_id", "in", list(source_ids)),
                    ]
                )
                old = old.filtered(lambda e: (e.case_id.id, e.rule_id.id, e.source_res_id, e.date) not in new_keys)
                touched.update(old.case_id.ids)
                old.unlink()
        existing = set()
        if not full and cases:
            for row in Event.search_read(
                [("process_id", "=", process.id), ("case_id", "in", [c.id for c in cases.values()])],
                ["case_id", "rule_id", "source_res_id", "date"],
            ):
                existing.add(
                    (row["case_id"][0], row["rule_id"] and row["rule_id"][0], row["source_res_id"], row["date"])
                )
        # source names, read once per model (prefetched) instead of one query per source
        source_ids = {}
        for rule, source_id, _target, _date in pending:
            source_ids.setdefault(rule.model_id.model, set()).add(source_id)
        names = {}
        for model_name, ids in source_ids.items():
            for record in self.env[model_name].sudo().with_context(active_test=False).browse(list(ids)).exists():
                names[(model_name, record.id)] = record.display_name
        vals_list = []
        for rule, source_id, target, date in pending:
            case = cases[target]
            key = (case.id, rule.id, source_id, date)
            if key in existing:
                continue
            existing.add(key)
            vals_list.append(
                {
                    "case_id": case.id,
                    "process_id": process.id,
                    "transaction_id": rule.transaction_id.id,
                    "rule_id": rule.id,
                    "date": date,
                    "source_model": rule.model_id.model,
                    "source_res_id": source_id,
                    "source_name": names.get((rule.model_id.model, source_id), False),
                }
            )
            touched.add(case.id)
        for offset in range(0, len(vals_list), 5000):
            Event.create(vals_list[offset : offset + 5000])

        # 5. rebuild the touched cases in batches
        touched_cases = Case.browse(sorted(touched)).exists()
        for offset in range(0, len(touched_cases), BATCH_SIZE):
            touched_cases[offset : offset + BATCH_SIZE]._mining_rebuild()
            self._mining_commit()
        process._mining_refresh_variants()

        log = self.env._(
            "%(cases)s cases rebuilt, %(events)s new events.",
            cases=len(touched_cases),
            events=len(vals_list),
        )
        if unlinked:
            log += " " + self.env._("%s events skipped: no case found through the link path.", unlinked)
        process.write(
            {
                "mining_watermark_message_id": max(last_message, watermark_message or 0),
                "mining_watermark_date": watermark_next,
                "mining_last_extraction": start,
                "mining_log": log,
            }
        )
        return True

    def _mining_refresh_variants(self):
        self.ensure_one()
        Variant = self.env["business.process.variant"].sudo()
        groups = (
            self.env["business.process.case"]
            .sudo()
            ._read_group([("process_id", "=", self.id), ("variant_id", "!=", False)], ["variant_id"], ["__count"])
        )
        counts = {variant.id: count for variant, count in groups}
        variants = Variant.search([("process_id", "=", self.id)])
        for variant in variants:
            if counts.get(variant.id):
                if variant.case_count != counts[variant.id]:
                    variant.case_count = counts[variant.id]
            else:
                variant.unlink()

    # ------------------------------------------------------------------
    # Case analysis
    # ------------------------------------------------------------------
    def _mining_deviations(self, seq, stages, stage_of, closed, names):
        """Compare a transaction sequence with the reference flow.

        Returns a list of ``(kind, message)`` with kind in skipped / wrong_order / rework /
        unexpected_end. Transactions outside the reference flow only count for rework and for
        the unexpected end of a closed case.
        """
        devs = []
        counts = {}
        for trans_id in seq:
            counts[trans_id] = counts.get(trans_id, 0) + 1
        first_seen = list(dict.fromkeys(seq))
        for trans_id in first_seen:
            if counts[trans_id] > 1:
                devs.append(("rework", self.env._("Rework: %s repeated", names[trans_id])))
        max_stage, max_trans = -1, None
        for trans_id in first_seen:
            stage = stage_of.get(trans_id)
            if stage is None:
                continue
            if stage < max_stage:
                devs.append(
                    (
                        "wrong_order",
                        self.env._(
                            "Wrong order: %(late)s before %(early)s",
                            late=names[max_trans],
                            early=names[trans_id],
                        ),
                    )
                )
            elif stage > max_stage:
                max_stage, max_trans = stage, trans_id
        unexpected = bool(closed and stages and seq[-1] not in stages[-1]["trans"])
        if unexpected:
            devs.append(("unexpected_end", self.env._("Unexpected end: %s", names[seq[-1]])))
        present = set(seq)
        limit = len(stages) if (closed and not unexpected) else max_stage
        for index in range(max(min(limit, len(stages)), 0)):
            stage = stages[index]
            for trans_id in sorted(stage["trans"] - stage["optional"]):
                if trans_id not in present:
                    devs.append(("skipped", self.env._("Skipped: %s", names[trans_id])))
        return devs

    def _mining_rebuild_cases(self, cases, now):
        self.ensure_one()
        stages, stage_of = self._mining_reference()
        end_ids = set(self.end_transaction_ids.ids)
        Records = self.env[self.case_model_id.model].sudo().with_context(active_test=False)
        has_company = "company_id" in Records._fields
        user_field = Records._fields.get("user_id")
        has_user = bool(user_field and user_field.comodel_name == "res.users")
        Variant = self.env["business.process.variant"].sudo()
        variants = {v.signature: v for v in Variant.search([("process_id", "=", self.id)])}
        all_events = cases.event_ids
        names = {t.id: t.name for t in all_events.transaction_id | self.step_ids.transaction_id}
        existing_ids = set(Records.browse(cases.mapped("res_id")).exists().ids)
        attributes = self.attribute_ids
        slas = self.sla_ids
        empty = cases.browse()
        positions = {}  # sequence -> event ids, written once per position
        for case in cases:
            events = case.event_ids.sorted(lambda e: (e.date, stage_of.get(e.transaction_id.id, 999), e.id))
            if not events:
                empty |= case
                continue
            for position, event in enumerate(events, 1):
                if event.sequence != position:
                    positions.setdefault(position, []).append(event.id)
            seq = [e.transaction_id.id for e in events]
            signature = ",".join(str(t) for t in seq)
            variant = variants.get(signature)
            if not variant:
                variant = Variant.create(
                    {
                        "process_id": self.id,
                        "signature": signature,
                        "name": " → ".join(names.get(t, str(t)) for t in seq),
                    }
                )
                variants[signature] = variant
            closed = seq[-1] in end_ids
            devs = self._mining_deviations(seq, stages, stage_of, closed, names)
            kinds = {kind for kind, _msg in devs}
            record = Records.browse(case.res_id)
            exists = case.res_id in existing_ids

            # SLA lines
            dates = {}
            for event in events:
                dates.setdefault(event.transaction_id.id, []).append(event.date)
            sla_vals = []
            for sla in slas:
                froms = dates.get(sla.from_transaction_id.id)
                if not froms:
                    continue
                date_from = froms[0]
                date_to = next((d for d in dates.get(sla.to_transaction_id.id, []) if d >= date_from), None)
                if date_to:
                    elapsed, completed = (date_to - date_from).total_seconds() / 86400.0, True
                elif not closed:
                    elapsed, completed = (now - date_from).total_seconds() / 86400.0, False
                else:
                    continue
                sla_vals.append(
                    {
                        "sla_id": sla.id,
                        "date_from": date_from,
                        "date_to": date_to or False,
                        "elapsed_days": elapsed,
                        "completed": completed,
                        "breached": elapsed > sla.limit_days,
                    }
                )

            attr_vals = []
            if exists:
                for attribute in attributes:
                    value_char, value_float = attribute._value_of(record)
                    attr_vals.append(
                        {"attribute_id": attribute.id, "value_char": value_char, "value_float": value_float}
                    )

            vals = {
                "name": record.display_name if exists else f"{self.case_model_id.model},{case.res_id}",
                "date_start": events[0].date,
                "date_last": events[-1].date,
                "duration_days": (events[-1].date - events[0].date).total_seconds() / 86400.0,
                "state": "closed" if closed else "open",
                "last_transaction_id": seq[-1],
                "variant_id": variant.id,
                "event_count": len(events),
                "conformant": not devs,
                "dev_skipped": "skipped" in kinds,
                "dev_wrong_order": "wrong_order" in kinds,
                "dev_rework": "rework" in kinds,
                "dev_unexpected_end": "unexpected_end" in kinds,
                "deviation": "\n".join(msg for _kind, msg in devs) or False,
                "sla_breached": any(v["breached"] for v in sla_vals),
                "attribute_value_ids": [(5, 0, 0)] + [(0, 0, v) for v in attr_vals],
                "sla_line_ids": [(5, 0, 0)] + [(0, 0, v) for v in sla_vals],
            }
            if exists:
                vals["company_id"] = record.company_id.id if has_company else self.company_id.id
                vals["user_id"] = record.user_id.id if has_user else False
            else:
                vals["company_id"] = case.company_id.id or self.company_id.id
            case.write(vals)
        Event = self.env["business.process.event"].sudo()
        for position, event_ids in positions.items():
            Event.browse(event_ids).write({"sequence": position})
        empty.unlink()

    # ------------------------------------------------------------------
    # Filters
    # ------------------------------------------------------------------
    @api.model
    def _mining_filter_domain(self, process, filters):
        """Domain on business.process.case for the explorer filters (JSON serialisable)."""
        domain = [("process_id", "=", process.id)]
        if filters.get("date_from"):
            domain.append(("date_start", ">=", filters["date_from"]))
        if filters.get("date_to"):
            domain.append(("date_start", "<=", f"{filters['date_to']} 23:59:59"))
        if filters.get("state") in ("open", "closed"):
            domain.append(("state", "=", filters["state"]))
        if filters.get("sla_only"):
            domain.append(("sla_breached", "=", True))
        if filters.get("variant_id"):
            domain.append(("variant_id", "=", int(filters["variant_id"])))
        for attr_id, value in (filters.get("attributes") or {}).items():
            attr = self.env["business.process.attribute"].browse(int(attr_id))
            if not attr.exists() or attr.process_id != process:
                continue
            if attr.attr_type == "numeric":
                low, high = (value or [None, None]) + [None, None][len(value or []) :]
                sub = [("attribute_id", "=", attr.id)]
                if low not in (None, ""):
                    sub.append(("value_float", ">=", float(low)))
                if high not in (None, ""):
                    sub.append(("value_float", "<=", float(high)))
                if len(sub) > 1:
                    domain.append(("attribute_value_ids", "any", sub))
            elif value:
                domain.append(
                    ("attribute_value_ids", "any", [("attribute_id", "=", attr.id), ("value_char", "=", value)])
                )
        return domain

    # ------------------------------------------------------------------
    # Explorer data
    # ------------------------------------------------------------------
    @api.model
    def get_mining_processes(self):
        processes = self.search([("case_model_id", "!=", False)], order="code, name")
        return [{"id": p.id, "name": p.name, "code": p.code} for p in processes]

    @api.model
    def get_mining_explorer_data(self, filters=None):
        filters = filters or {}
        processes = self.get_mining_processes()
        process = self.browse(int(filters["process_id"])) if filters.get("process_id") else self.browse()
        if not process and processes:
            process = self.browse(processes[0]["id"])
        if not process:
            return {"processes": processes, "process": False}
        process.check_access("read")
        # the aggregates below are raw SQL: write pending ORM changes first
        self.env.flush_all()
        domain = self._mining_filter_domain(process, filters)
        case_ids = self.env["business.process.case"].search(domain).ids
        result = {
            "processes": processes,
            "process": {"id": process.id, "name": process.name},
            "domain": domain,
            "filter_options": process._mining_filter_options(
                self.env["business.process.case"].search([("process_id", "=", process.id)]).ids
            ),
            "reference_flow": " → ".join(
                s.transaction_id.name for s in process.step_ids.sorted(lambda s: (s.sequence, s.id)) if s.transaction_id
            ),
        }
        result.update(process._mining_kpis(case_ids))
        result["map"] = process._mining_map(case_ids)
        result["variants"] = process._mining_variants(case_ids)
        result["bottlenecks"] = process._mining_bottlenecks(case_ids, result["map"]["edges"])
        result["conformance"] = process._mining_conformance(case_ids)
        result["sla"] = process._mining_sla(case_ids)
        result["trend"] = process._mining_trend(case_ids)
        return result

    def _mining_filter_options(self, case_ids):
        """Values of the categorical attributes, only on the cases visible to the user."""
        self.ensure_one()
        options = []
        for attr in self.attribute_ids:
            values = []
            if attr.attr_type == "categorical":
                rows = self.env.execute_query(
                    SQL(
                        """SELECT value_char, count(*) FROM business_process_case_attribute
                           WHERE attribute_id = %s AND value_char IS NOT NULL AND case_id = ANY(%s)
                           GROUP BY value_char ORDER BY count(*) DESC, value_char LIMIT 200""",
                        attr.id,
                        case_ids,
                    )
                )
                values = [row[0] for row in rows]
            options.append({"id": attr.id, "name": attr.name, "type": attr.attr_type, "values": values})
        return options

    def _mining_kpis(self, case_ids):
        row = self.env.execute_query(
            SQL(
                """SELECT count(*),
                          count(*) FILTER (WHERE state = 'closed'),
                          percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_days)
                              FILTER (WHERE state = 'closed'),
                          avg(duration_days) FILTER (WHERE state = 'closed'),
                          count(*) FILTER (WHERE conformant),
                          count(*) FILTER (WHERE sla_breached),
                          count(*) FILTER (WHERE dev_rework)
                   FROM business_process_case WHERE id = ANY(%s)""",
                case_ids,
            )
        )[0]
        total = row[0] or 0

        def pct(value):
            return round(100.0 * (value or 0) / total, 1) if total else 0.0

        return {
            "kpi": {
                "cases": total,
                "closed": row[1] or 0,
                "open": total - (row[1] or 0),
                "median_days": row[2] or 0.0,
                "average_days": float(row[3] or 0.0),
                "conformant_pct": pct(row[4]),
                "sla_breached_pct": pct(row[5]),
                "rework_pct": pct(row[6]),
            }
        }

    def _mining_transaction_names(self, ids):
        return {t.id: t.name for t in self.env["business.transaction"].browse(list(ids))}

    def _mining_map(self, case_ids):
        nodes = self.env.execute_query(
            SQL(
                """SELECT transaction_id, count(*), count(DISTINCT case_id)
                   FROM business_process_event WHERE case_id = ANY(%s) GROUP BY transaction_id""",
                case_ids,
            )
        )
        edges = self.env.execute_query(
            SQL(
                """SELECT a.transaction_id, b.transaction_id, count(*), count(DISTINCT a.case_id),
                          percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM b.date - a.date)),
                          percentile_cont(0.9) WITHIN GROUP (ORDER BY extract(epoch FROM b.date - a.date)),
                          sum(extract(epoch FROM b.date - a.date))
                   FROM business_process_event a
                   JOIN business_process_event b ON b.case_id = a.case_id AND b.sequence = a.sequence + 1
                   WHERE a.case_id = ANY(%s)
                   GROUP BY a.transaction_id, b.transaction_id""",
                case_ids,
            )
        )
        starts = self.env.execute_query(
            SQL(
                """SELECT transaction_id, count(*) FROM business_process_event
                   WHERE case_id = ANY(%s) AND sequence = 1 GROUP BY transaction_id""",
                case_ids,
            )
        )
        ends = self.env.execute_query(
            SQL(
                """SELECT e.transaction_id, count(*) FROM business_process_event e
                   JOIN business_process_case c ON c.id = e.case_id
                   WHERE c.id = ANY(%s) AND c.state = 'closed' AND e.sequence = c.event_count
                   GROUP BY e.transaction_id""",
                case_ids,
            )
        )
        names = self._mining_transaction_names([n[0] for n in nodes])
        return {
            "nodes": [
                {"id": str(tid), "name": names.get(tid, ""), "count": count, "cases": cases}
                for tid, count, cases in nodes
            ],
            "edges": [
                {
                    "source": str(src),
                    "target": str(dst),
                    "count": count,
                    "cases": cases,
                    "median": float(median or 0.0),
                    "p90": float(p90 or 0.0),
                    "total": float(total or 0.0),
                }
                for src, dst, count, cases, median, p90, total in edges
            ],
            "starts": [{"target": str(tid), "count": count} for tid, count in starts],
            "ends": [{"source": str(tid), "count": count} for tid, count in ends],
        }

    def _mining_variants(self, case_ids):
        rows = self.env.execute_query(
            SQL(
                """SELECT c.variant_id, v.name, count(*),
                          percentile_cont(0.5) WITHIN GROUP (ORDER BY c.duration_days), avg(c.duration_days)
                   FROM business_process_case c JOIN business_process_variant v ON v.id = c.variant_id
                   WHERE c.id = ANY(%s) GROUP BY c.variant_id, v.name ORDER BY count(*) DESC, c.variant_id""",
                case_ids,
            )
        )
        total = len(case_ids) or 1
        return [
            {
                "id": vid,
                "name": name,
                "cases": count,
                "share": round(100.0 * count / total, 1),
                "median_days": float(median or 0.0),
                "average_days": float(avg or 0.0),
            }
            for vid, name, count, median, avg in rows
        ]

    def _mining_bottlenecks(self, case_ids, edges):
        """Transitions by total waiting time, with the categorical attribute value adding most wait."""
        drivers = {}
        rows = self.env.execute_query(
            SQL(
                """SELECT a.transaction_id, b.transaction_id, v.attribute_id, v.value_char, count(*),
                          percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM b.date - a.date))
                   FROM business_process_event a
                   JOIN business_process_event b ON b.case_id = a.case_id AND b.sequence = a.sequence + 1
                   JOIN business_process_case_attribute v ON v.case_id = a.case_id
                   JOIN business_process_attribute pa ON pa.id = v.attribute_id AND pa.attr_type = 'categorical'
                   WHERE a.case_id = ANY(%s) AND v.value_char IS NOT NULL
                   GROUP BY a.transaction_id, b.transaction_id, v.attribute_id, v.value_char
                   HAVING count(*) >= 2""",
                case_ids,
            )
        )
        medians = {(e["source"], e["target"]): e["median"] for e in edges}
        for src, dst, attr_id, value, count, median in rows:
            key = (str(src), str(dst))
            base = medians.get(key) or 0.0
            excess = count * ((median or 0.0) - base)
            if excess <= 0:
                continue
            if key not in drivers or excess > drivers[key]["excess"]:
                drivers[key] = {
                    "attribute_id": attr_id,
                    "value": value,
                    "cases": count,
                    "median": float(median or 0.0),
                    "pct": round(100.0 * ((median or 0.0) - base) / base, 0) if base else 0.0,
                    "excess": excess,
                }
        attr_names = {a.id: a.name for a in self.attribute_ids}
        result = []
        for edge in sorted(edges, key=lambda e: e["count"] * e["median"], reverse=True):
            if edge["source"] == edge["target"] and not edge["median"]:
                continue
            driver = drivers.get((edge["source"], edge["target"]))
            if driver:
                driver = dict(driver, attribute=attr_names.get(driver["attribute_id"], ""))
            result.append(
                {
                    "source": edge["source"],
                    "target": edge["target"],
                    "cases": edge["count"],
                    "median": edge["median"],
                    "p90": edge["p90"],
                    "waiting": edge["count"] * edge["median"],
                    "driver": driver or False,
                }
            )
        return result

    def _mining_conformance(self, case_ids):
        row = self.env.execute_query(
            SQL(
                """SELECT count(*) FILTER (WHERE dev_skipped), count(*) FILTER (WHERE dev_wrong_order),
                          count(*) FILTER (WHERE dev_rework), count(*) FILTER (WHERE dev_unexpected_end)
                   FROM business_process_case WHERE id = ANY(%s)""",
                case_ids,
            )
        )[0]
        total = len(case_ids) or 1
        names = [
            self.env._("Skipped activity"),
            self.env._("Wrong order"),
            self.env._("Rework loop"),
            self.env._("Unexpected end"),
        ]
        labels = list(zip(DEVIATION_FIELDS, names, strict=True))
        types = [
            {"field": field, "name": label, "cases": row[i] or 0, "share": round(100.0 * (row[i] or 0) / total, 1)}
            for i, (field, label) in enumerate(labels)
        ]
        deviations = self.env.execute_query(
            SQL(
                """SELECT msg, count(DISTINCT id) FROM (
                       SELECT id, unnest(string_to_array(deviation, E'\\n')) AS msg
                       FROM business_process_case WHERE id = ANY(%s) AND deviation IS NOT NULL) d
                   GROUP BY msg ORDER BY count(DISTINCT id) DESC, msg LIMIT %s""",
                case_ids,
                TOP_DEVIATIONS,
            )
        )
        return {"types": types, "deviations": [{"name": msg, "cases": count} for msg, count in deviations]}

    def _mining_sla(self, case_ids):
        self.ensure_one()
        slas = []
        for sla in self.sla_ids:
            row = self.env.execute_query(
                SQL(
                    """SELECT count(*) FILTER (WHERE completed OR breached), count(*) FILTER (WHERE breached),
                              percentile_cont(0.5) WITHIN GROUP (ORDER BY elapsed_days) FILTER (WHERE completed)
                       FROM business_process_case_sla WHERE sla_id = %s AND case_id = ANY(%s)""",
                    sla.id,
                    case_ids,
                )
            )[0]
            measured = row[0] or 0
            slas.append(
                {
                    "id": sla.id,
                    "name": sla.name,
                    "from": sla.from_transaction_id.name,
                    "to": sla.to_transaction_id.name,
                    "limit_days": sla.limit_days,
                    "measured": measured,
                    "breached": row[1] or 0,
                    "breached_pct": round(100.0 * (row[1] or 0) / measured, 1) if measured else 0.0,
                    "median_days": float(row[2] or 0.0),
                }
            )
        weeks = self.env.execute_query(
            SQL(
                """SELECT date_trunc('week', coalesce(s.date_to, s.date_from))::date,
                          count(*) FILTER (WHERE s.breached), count(*) FILTER (WHERE NOT s.breached)
                   FROM business_process_case_sla s
                   WHERE s.case_id = ANY(%s) AND (s.completed OR s.breached)
                   GROUP BY 1 ORDER BY 1""",
                case_ids,
            )
        )
        breached = self.env.execute_query(
            SQL(
                """SELECT c.id, c.name, sla.name, s.elapsed_days, sla.limit_days, c.user_id, c.state
                   FROM business_process_case_sla s
                   JOIN business_process_case c ON c.id = s.case_id
                   JOIN business_process_sla sla ON sla.id = s.sla_id
                   WHERE s.case_id = ANY(%s) AND s.breached
                   ORDER BY s.elapsed_days DESC LIMIT %s""",
                case_ids,
                TOP_BREACHED,
            )
        )
        users = {u.id: u.name for u in self.env["res.users"].browse([r[5] for r in breached if r[5]])}
        sla_names = {sla.id: sla.name for sla in self.sla_ids}
        return {
            "slas": [dict(s, name=sla_names.get(s["id"], s["name"])) for s in slas],
            "weeks": [{"week": fields.Date.to_string(w), "breached": b, "within": ok} for w, b, ok in weeks],
            "breached_cases": [
                {
                    "case_id": cid,
                    "name": name,
                    "sla": sla_name if isinstance(sla_name, str) else self._mining_jsonb_name(sla_name),
                    "elapsed_days": float(elapsed or 0.0),
                    "limit_days": float(limit or 0.0),
                    "user": users.get(uid, ""),
                    "state": state,
                }
                for cid, name, sla_name, elapsed, limit, uid, state in breached
            ],
        }

    def _mining_jsonb_name(self, value):
        """Translated char columns come back as dicts: pick the user's language."""
        if not isinstance(value, dict):
            return value or ""
        lang = self.env.lang or "en_US"
        return value.get(lang) or value.get("en_US") or next(iter(value.values()), "")

    def _mining_trend(self, case_ids):
        rows = self.env.execute_query(
            SQL(
                """SELECT date_trunc('week', date_last)::date,
                          percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_days), count(*)
                   FROM business_process_case WHERE id = ANY(%s) AND state = 'closed'
                   GROUP BY 1 ORDER BY 1""",
                case_ids,
            )
        )
        return [
            {"week": fields.Date.to_string(week), "median_days": float(median or 0.0), "closed": count}
            for week, median, count in rows
        ]
