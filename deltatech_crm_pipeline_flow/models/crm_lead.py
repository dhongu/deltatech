from collections import defaultdict

from odoo import api, models
from odoo.fields import Domain
from odoo.tools import SQL


class CrmLead(models.Model):
    _inherit = "crm.lead"

    @api.model
    def get_pipeline_flow(self, domain=None):
        """Rebuild the stage path of every opportunity matching ``domain`` and aggregate it.

        Returns a dict with ``nodes`` (the "Created" source, the stages, "Lost"), ``links``
        (aggregated transitions, each with its count, value and opportunity ids) and ``totals``.
        Lost opportunities are archived; they are included unless the domain filters on
        ``active`` itself.
        """
        domain = Domain(domain or [])
        leads = self._pipeline_flow_search(domain)
        currency = self.env.company.currency_id
        result = {
            "currency_id": currency.id,
            "nodes": [],
            "links": [],
            "totals": dict.fromkeys(
                (
                    "count",
                    "value",
                    "won_count",
                    "won_value",
                    "lost_count",
                    "lost_value",
                    "open_count",
                    "open_value",
                ),
                0,
            ),
        }
        if not leads:
            return result

        paths = self._pipeline_flow_paths(leads)
        leads = leads.filtered(lambda lead: lead.id in paths)
        stages = self.env["crm.stage"].browse({stage_id for path in paths.values() for stage_id in path})
        stages = stages.sorted(lambda s: (s.is_won, s.sequence, s.id))
        column = {}
        col = 0
        for stage in stages:
            if not stage.is_won:
                col += 1
            column[stage.id] = col
        last_column = col + 1
        for stage in stages.filtered("is_won"):
            column[stage.id] = last_column

        links = {}
        node_leads = defaultdict(set)
        totals = result["totals"]

        def add_link(source, target, lead, backward=False):
            link = links.setdefault(
                (source, target),
                {"source": source, "target": target, "count": 0, "value": 0.0, "lead_ids": [], "backward": backward},
            )
            link["count"] += 1
            link["value"] += lead.expected_revenue
            link["lead_ids"].append(lead.id)

        for lead in leads:
            path = paths[lead.id]
            value = lead.expected_revenue
            totals["count"] += 1
            totals["value"] += value
            node_leads["created"].add(lead.id)
            previous = "created"
            for stage_id in path:
                node_key = f"stage_{stage_id}"
                node_leads[node_key].add(lead.id)
                backward = previous != "created" and column[stage_id] <= column[int(previous[6:])]
                add_link(previous, node_key, lead, backward=backward)
                previous = node_key
            if lead.won_status == "lost":
                node_leads["lost"].add(lead.id)
                add_link(previous, "lost", lead)
                totals["lost_count"] += 1
                totals["lost_value"] += value
            elif lead.won_status == "won":
                totals["won_count"] += 1
                totals["won_value"] += value
            else:
                totals["open_count"] += 1
                totals["open_value"] += value

        open_by_stage = defaultdict(lambda: [0, 0.0])
        for lead in leads.filtered(lambda lead: lead.won_status == "pending"):
            stage_key = f"stage_{paths[lead.id][-1]}"
            open_by_stage[stage_key][0] += 1
            open_by_stage[stage_key][1] += lead.expected_revenue

        nodes = [{"id": "created", "kind": "source", "name": self.env._("Created"), "column": 0, "sequence": 0}]
        for stage in stages:
            nodes.append(
                {
                    "id": f"stage_{stage.id}",
                    "res_id": stage.id,
                    "kind": "won" if stage.is_won else "stage",
                    "name": stage.name,
                    "column": column[stage.id],
                    "sequence": stage.sequence,
                    "open_count": open_by_stage[f"stage_{stage.id}"][0],
                    "open_value": open_by_stage[f"stage_{stage.id}"][1],
                }
            )
        if node_leads["lost"]:
            nodes.append(
                {"id": "lost", "kind": "lost", "name": self.env._("Lost"), "column": last_column, "sequence": 0}
            )
        for node in nodes:
            node["lead_ids"] = sorted(node_leads[node["id"]])
        result["nodes"] = nodes
        result["links"] = list(links.values())
        return result

    @api.model
    def _pipeline_flow_search(self, domain):
        """Search the opportunities, adding the lost (archived) ones unless the domain decides itself."""
        if any(condition.field_expr == "active" for condition in domain.iter_conditions()):
            return self.search(domain)
        domain &= Domain("active", "=", True) | Domain("won_status", "=", "lost")
        return self.with_context(active_test=False).search(domain)

    def _pipeline_flow_paths(self, leads):
        """Return {lead_id: [stage_id, ...]}, the ordered stages each lead went through."""
        stage_field = self.env["ir.model.fields"]._get("crm.lead", "stage_id")
        self.env["mail.message"].flush_model(["model", "res_id", "date"])
        self.env["mail.tracking.value"].flush_model(["field_id", "old_value_integer", "new_value_integer"])
        rows = self.env.execute_query(
            SQL(
                """
                SELECT msg.res_id, val.old_value_integer, val.new_value_integer
                  FROM mail_tracking_value val
                  JOIN mail_message msg ON msg.id = val.mail_message_id
                 WHERE val.field_id = %s
                   AND msg.model = 'crm.lead'
                   AND msg.res_id = ANY(%s)
              ORDER BY msg.res_id, msg.date, msg.id, val.id
                """,
                stage_field.id,
                leads.ids,
            )
        )
        tracked_stage_ids = {stage_id for row in rows for stage_id in row[1:] if stage_id}
        existing = set(self.env["crm.stage"].browse(tracked_stage_ids).exists().ids)
        paths = defaultdict(list)
        for lead_id, old_stage_id, new_stage_id in rows:
            path = paths[lead_id]
            if not path and old_stage_id in existing:
                path.append(old_stage_id)
            if new_stage_id in existing and (not path or path[-1] != new_stage_id):
                path.append(new_stage_id)
        for lead in leads:
            path = paths[lead.id]
            if lead.stage_id and (not path or path[-1] != lead.stage_id.id):
                path.append(lead.stage_id.id)
        return {lead.id: paths[lead.id] for lead in leads if paths[lead.id]}
