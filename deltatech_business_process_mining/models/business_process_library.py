# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class BusinessProcessLibrary(models.AbstractModel):
    """Import the process-mining configuration shipped in ``process.json`` (key ``mining``).

    Format::

        "mining": {
            "case_model": "sale.order",
            "case_domain": "[]",
            "end_transactions": ["O2C-PAID"],
            "transactions": [
                {"code": "O2C-CONF", "name": "Order Confirmed",
                 "rules": [{"model": "sale.order", "rule_type": "tracking", "field": "state",
                            "new_value": "sale", "link_path": ""}]}
            ],
            "steps": {"<step name>": {"transaction": "O2C-CONF", "optional": false,
                                      "parallel_group": ""}},
            "attributes": [{"name": "Salesperson", "field_path": "user_id", "type": "categorical"}],
            "slas": [{"name": "...", "from": "O2C-CONF", "to": "O2C-DLV", "limit_days": 3}]
        }

    Rules whose model is not installed are skipped (logged), so a library entry for sales
    can be imported in a database without accounting.
    """

    _inherit = "business.process.library"

    @api.model
    def _load_process(self, data, project=None, include_durations=True):
        process = super()._load_process(data, project=project, include_durations=include_durations)
        if process and data.get("mining"):
            self._load_mining(process, data["mining"])
        return process

    @api.model
    def _get_or_create_mining_transaction(self, vals):
        Transaction = self.env["business.transaction"]
        transaction = Transaction.search([("code", "=", vals["code"])], limit=1)
        if not transaction:
            transaction = Transaction.create(
                {"code": vals["code"], "name": vals.get("name") or vals["code"], "transaction_type": "tr"}
            )
        for rule in vals.get("rules") or []:
            self._get_or_create_mining_rule(transaction, rule)
        return transaction

    @api.model
    def _get_or_create_mining_rule(self, transaction, rule):
        model = self.env["ir.model"]._get(rule.get("model"))
        if not model or rule.get("model") not in self.env:
            _logger.info("Process mining library: model %s not installed — rule skipped", rule.get("model"))
            return False
        field = False
        if rule.get("field"):
            field = self.env["ir.model.fields"]._get(rule["model"], rule["field"])
            if not field:
                _logger.info("Process mining library: field %s.%s missing — rule skipped", rule["model"], rule["field"])
                return False
        link_path = rule.get("link_path") or False
        if link_path:
            target = rule["model"]
            for part in link_path.split("."):
                field_obj = self.env[target]._fields.get(part)
                if not field_obj or not field_obj.relational:
                    _logger.info("Process mining library: link path %s invalid — rule skipped", link_path)
                    return False
                target = field_obj.comodel_name
        Rule = self.env["business.transaction.event.rule"]
        domain = [
            ("transaction_id", "=", transaction.id),
            ("model_id", "=", model.id),
            ("rule_type", "=", rule.get("rule_type") or "create"),
            ("field_id", "=", field.id if field else False),
            ("link_path", "=", link_path),
        ]
        existing = Rule.search(domain, limit=1)
        if existing:
            return existing
        return Rule.create(
            {
                "transaction_id": transaction.id,
                "model_id": model.id,
                "rule_type": rule.get("rule_type") or "create",
                "field_id": field.id if field else False,
                "new_value": rule.get("new_value") or False,
                "domain": rule.get("domain") or "[]",
                "link_path": link_path,
            }
        )

    @api.model
    def _load_mining(self, process, mining):
        case_model = self.env["ir.model"]._get(mining.get("case_model"))
        if not case_model or mining.get("case_model") not in self.env:
            _logger.info("Process mining library: case model %s not installed", mining.get("case_model"))
            return False
        transactions = {}
        for vals in mining.get("transactions") or []:
            transactions[vals["code"]] = self._get_or_create_mining_transaction(vals)
        steps = mining.get("steps") or {}
        for step in process.step_ids:
            cfg = steps.get(step.name)
            if not cfg:
                continue
            step.write(
                {
                    "transaction_id": transactions.get(cfg.get("transaction"), step.transaction_id).id,
                    "mining_optional": bool(cfg.get("optional")),
                    "mining_parallel_group": cfg.get("parallel_group") or False,
                }
            )
        end_ids = [transactions[c].id for c in mining.get("end_transactions") or [] if c in transactions]
        process.write(
            {
                "case_model_id": case_model.id,
                "case_domain": mining.get("case_domain") or "[]",
                "end_transaction_ids": [(6, 0, end_ids)],
                "attribute_ids": [
                    (
                        0,
                        0,
                        {
                            "name": attr["name"],
                            "field_path": attr["field_path"],
                            "attr_type": attr.get("type") or "categorical",
                            "sequence": index,
                        },
                    )
                    for index, attr in enumerate(mining.get("attributes") or [])
                    if self._mining_path_valid(mining["case_model"], attr.get("field_path"))
                ],
                "sla_ids": [
                    (
                        0,
                        0,
                        {
                            "name": sla["name"],
                            "from_transaction_id": transactions[sla["from"]].id,
                            "to_transaction_id": transactions[sla["to"]].id,
                            "limit_days": sla.get("limit_days") or 1.0,
                        },
                    )
                    for sla in mining.get("slas") or []
                    if sla.get("from") in transactions and sla.get("to") in transactions
                ],
            }
        )
        return True

    @api.model
    def _mining_path_valid(self, model_name, path):
        if not path:
            return False
        for part in path.split("."):
            field = self.env[model_name]._fields.get(part)
            if not field:
                return False
            if field.relational:
                model_name = field.comodel_name
        return True
