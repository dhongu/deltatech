# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import datetime, timedelta

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import SQL

T0 = datetime(2026, 1, 5, 8, 0, 0)


@tagged("post_install", "-at_install")
class TestProcessMining(TransactionCase):
    """Process mining on res.partner (base only): a company partner is the case.

    Reference flow: Created → Invoice address → (Contact added ∥ Delivery address) → Closed.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.partner_model = env["ir.model"]._get("res.partner")
        cls.f_type = env["ir.model.fields"]._get("res.partner", "type")
        cls.f_date = env["ir.model.fields"]._get("business.process", "date_end_bbp")
        cls.bp_model = env["ir.model"]._get("business.process")
        Transaction = env["business.transaction"]
        Rule = env["business.transaction.event.rule"]
        cls.t_created = Transaction.create({"name": "Created", "code": "TPM-CRE"})
        cls.t_invoice = Transaction.create({"name": "Invoice address", "code": "TPM-INV"})
        cls.t_contact = Transaction.create({"name": "Contact added", "code": "TPM-CON"})
        cls.t_delivery = Transaction.create({"name": "Delivery address", "code": "TPM-DLV"})
        cls.t_closed = Transaction.create({"name": "Closed", "code": "TPM-CLS"})
        cls.r_created = Rule.create(
            {"transaction_id": cls.t_created.id, "model_id": cls.partner_model.id, "rule_type": "create"}
        )
        cls.r_invoice = Rule.create(
            {
                "transaction_id": cls.t_invoice.id,
                "model_id": cls.partner_model.id,
                "rule_type": "tracking",
                "field_id": cls.f_type.id,
                "new_value": "invoice",
            }
        )
        cls.r_contact = Rule.create(
            {
                "transaction_id": cls.t_contact.id,
                "model_id": cls.partner_model.id,
                "rule_type": "create",
                "link_path": "parent_id",
                "domain": "[('parent_id', '!=', False)]",
            }
        )
        cls.r_delivery = Rule.create(
            {
                "transaction_id": cls.t_delivery.id,
                "model_id": cls.partner_model.id,
                "rule_type": "tracking",
                "field_id": cls.f_type.id,
                "new_value": "delivery",
            }
        )
        cls.r_closed = Rule.create(
            {
                "transaction_id": cls.t_closed.id,
                "model_id": cls.bp_model.id,
                "rule_type": "date",
                "field_id": cls.f_date.id,
                "link_path": "customer_id",
                "domain": "[('customer_id', '!=', False)]",
            }
        )
        cls.project = project = env["business.project"].create({"name": "PM project", "project_type": "remote"})
        cls.area = env["business.area"].create({"name": "PM area"})
        cls.process = env["business.process"].create(
            {
                "name": "Partner onboarding",
                "project_id": project.id,
                "area_id": cls.area.id,
                "case_model_id": cls.partner_model.id,
                "case_domain": "[('is_company', '=', True), ('ref', '=like', 'TPM%')]",
                "end_transaction_ids": [(6, 0, cls.t_closed.ids)],
            }
        )
        Step = env["business.process.step"]
        cls.steps = Step
        for seq, (name, trans, group) in enumerate(
            [
                ("Create", cls.t_created, False),
                ("Invoice", cls.t_invoice, False),
                ("Contact", cls.t_contact, "g1"),
                ("Delivery", cls.t_delivery, "g1"),
                ("Close", cls.t_closed, False),
            ]
        ):
            cls.steps |= Step.create(
                {
                    "name": name,
                    "process_id": cls.process.id,
                    "sequence": (seq + 1) * 10,
                    "transaction_id": trans.id,
                    "mining_parallel_group": group,
                }
            )
        cls.attr_user = env["business.process.attribute"].create(
            {"process_id": cls.process.id, "name": "Salesperson", "field_path": "user_id"}
        )
        cls.attr_country = env["business.process.attribute"].create(
            {"process_id": cls.process.id, "name": "Country", "field_path": "country_id"}
        )
        cls.attr_color = env["business.process.attribute"].create(
            {"process_id": cls.process.id, "name": "Color", "field_path": "color", "attr_type": "numeric"}
        )
        cls.sla = env["business.process.sla"].create(
            {
                "process_id": cls.process.id,
                "name": "Invoice to close",
                "from_transaction_id": cls.t_invoice.id,
                "to_transaction_id": cls.t_closed.id,
                "limit_days": 3,
            }
        )
        cls.user_a = env["res.users"].create({"name": "PM Alice", "login": "pm_alice"})
        cls.user_b = env["res.users"].create({"name": "PM Bob", "login": "pm_bob"})
        cls.ro = env.ref("base.ro")
        cls.ie = env.ref("base.ie")

    # ------------------------------------------------------------------ helpers
    def _set_create_date(self, record, date):
        self.env.cr.execute(
            SQL("UPDATE %s SET create_date = %s WHERE id = %s", SQL.identifier(record._table), date, record.id)
        )
        record.invalidate_recordset(["create_date"])

    def _track(self, partner, value_label, date):
        message = (
            self.env["mail.message"]
            .sudo()
            .create(
                {
                    "model": "res.partner",
                    "res_id": partner.id,
                    "message_type": "notification",
                    "date": date,
                    "body": "",
                }
            )
        )
        self.env["mail.tracking.value"].sudo().create(
            {"field_id": self.f_type.id, "mail_message_id": message.id, "new_value_char": value_label}
        )
        return message

    def _company(self, ref, user=None, country=None, color=0, **kw):
        company = self.env["res.partner"].create(
            {
                "name": f"Company {ref}",
                "ref": ref,
                "is_company": True,
                "user_id": (user or self.user_a).id,
                "country_id": (country or self.ro).id,
                "color": color,
                **kw,
            }
        )
        self._set_create_date(company, T0)
        return company

    def _contact(self, company, day):
        contact = self.env["res.partner"].create({"name": f"Contact {company.ref}", "parent_id": company.id})
        self._set_create_date(contact, T0 + timedelta(days=day))
        return contact

    def _close(self, company, day):
        return self.env["business.process"].create(
            {
                "name": f"Close {company.ref}",
                "project_id": self.project.id,
                "area_id": self.area.id,
                "customer_id": company.id,
                "date_end_bbp": (T0 + timedelta(days=day)).date(),
            }
        )

    def _full_case(self, ref, invoice_day=1, delivery_day=2, contact_day=3, close_day=4, user=None, country=None, **kw):
        company = self._company(ref, user=user, country=country, **kw)
        self._track(company, "Invoice", T0 + timedelta(days=invoice_day))
        if delivery_day is not None:
            self._track(company, "Delivery", T0 + timedelta(days=delivery_day))
        if contact_day is not None:
            self._contact(company, contact_day)
        if close_day is not None:
            self._close(company, close_day)
        return company

    def _case(self, partner):
        return self.env["business.process.case"].search(
            [("process_id", "=", self.process.id), ("res_id", "=", partner.id)]
        )

    def _seq(self, case):
        return [e.transaction_id for e in case.event_ids.sorted("sequence")]

    # ------------------------------------------------------------------ CA1
    def test_ca1_test_rules(self):
        """CA1: Test Rules counts the events each rule would produce."""
        self._full_case("TPM1")
        self._full_case("TPM2", delivery_day=None)
        self.r_invoice.action_test_rule()
        self.assertGreaterEqual(self.r_invoice.test_count, 2)
        self.r_delivery.action_test_rule()
        self.assertGreaterEqual(self.r_delivery.test_count, 1)
        # partner.type is not tracked in base: the rule warns
        self.assertTrue(self.r_invoice.test_message)
        action = self.process.action_mining_test_rules()
        self.assertEqual(action["res_model"], "business.transaction.event.rule")
        rules = self.env["business.transaction.event.rule"].search(action["domain"])
        self.assertEqual(rules, self.process._mining_rules())
        self.assertTrue(all(rules.mapped(lambda r: r.test_count >= 0)))

    def test_ca1_selection_label_matching(self):
        """CA1: a selection rule matches the stored label, not only the technical value."""
        company = self._company("TPM3")
        self._track(company, "Invoice", T0)
        self._track(company, "Other", T0)
        events = self.r_invoice._collect_events()
        self.assertIn((company.id, T0), events)
        self.assertEqual(len([e for e in events if e[0] == company.id]), 1)

    # ------------------------------------------------------------------ CA2 / CA3
    def test_ca2_cases_and_events(self):
        """CA2: one case per matching record, start = first event, events in order."""
        company = self._full_case("TPM10")
        self.env["res.partner"].create({"name": "Not a case", "is_company": True, "ref": "XXX"})
        self.process.action_mining_extract()
        case = self._case(company)
        self.assertEqual(len(case), 1)
        self.assertEqual(self.process.mining_case_count, 1)
        self.assertEqual(case.date_start, case.event_ids.sorted("sequence")[0].date)
        self.assertEqual(
            self._seq(case),
            [self.t_created, self.t_invoice, self.t_delivery, self.t_contact, self.t_closed],
        )
        dates = case.event_ids.sorted("sequence").mapped("date")
        self.assertEqual(dates, sorted(dates))
        self.assertEqual(case.name, company.display_name)

    def test_ca3_link_path(self):
        """CA3: an event of a related document is attached through the link path."""
        company = self._full_case("TPM20")
        self.process.action_mining_extract()
        case = self._case(company)
        contact_events = case.event_ids.filtered(lambda e: e.transaction_id == self.t_contact)
        self.assertEqual(len(contact_events), 1)
        self.assertEqual(contact_events.source_res_id, company.child_ids.id)

    def test_ca3_one_document_two_cases(self):
        """CA3: a source document linked to two case records produces an event on both."""
        rule = self.env["business.transaction.event.rule"].create(
            {
                "transaction_id": self.t_contact.id,
                "model_id": self.env["ir.model"]._get("res.partner.category").id,
                "rule_type": "create",
                "link_path": "partner_ids",
            }
        )
        self.assertEqual(rule.case_model_id.model, "res.partner")
        first = self._full_case("TPM21")
        second = self._full_case("TPM22")
        self.env["res.partner.category"].create({"name": "TPM tag", "partner_ids": [(6, 0, (first | second).ids)]})
        self.process.action_mining_extract()
        for company in first | second:
            self.assertTrue(self._case(company).event_ids.filtered(lambda e, r=rule: e.rule_id == r))

    def test_ca3_invalid_link_path(self):
        """CA3: a link path that is not relational is refused."""
        with self.assertRaises(ValidationError):
            self.env["business.transaction.event.rule"].create(
                {
                    "transaction_id": self.t_contact.id,
                    "model_id": self.partner_model.id,
                    "rule_type": "create",
                    "link_path": "name",
                }
            )

    # ------------------------------------------------------------------ CA4
    def test_ca4_state_and_kpis(self):
        """CA4: closed when the last event is an end activity; KPIs on closed cases."""
        closed = self._full_case("TPM30", close_day=4)
        opened = self._full_case("TPM31", close_day=None)
        self.process.action_mining_extract()
        self.assertEqual(self._case(closed).state, "closed")
        self.assertEqual(self._case(opened).state, "open")
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        kpi = data["kpi"]
        self.assertEqual(kpi["cases"], 2)
        self.assertEqual(kpi["closed"], 1)
        self.assertEqual(kpi["open"], 1)
        self.assertAlmostEqual(kpi["median_days"], self._case(closed).duration_days, places=2)

    # ------------------------------------------------------------------ CA5
    def test_ca5_variants(self):
        """CA5: distinct sequences become variants; selecting one filters the data."""
        self._full_case("TPM40")
        self._full_case("TPM41")
        self._full_case("TPM42", delivery_day=None)
        self.process.action_mining_extract()
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        self.assertEqual(len(data["variants"]), 2)
        top = data["variants"][0]
        self.assertEqual(top["cases"], 2)
        self.assertAlmostEqual(top["share"], 66.7)
        filtered = self.env["business.process"].get_mining_explorer_data(
            {"process_id": self.process.id, "variant_id": top["id"]}
        )
        self.assertEqual(filtered["kpi"]["cases"], 2)
        self.assertEqual(self.process.mining_variant_count, 2)

    # ------------------------------------------------------------------ CA6
    def test_ca6_map(self):
        """CA6: nodes are activities, edges are transitions with frequency and median duration."""
        self._full_case("TPM50")
        self._full_case("TPM51")
        self.process.action_mining_extract()
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        nodes = {n["id"]: n for n in data["map"]["nodes"]}
        self.assertEqual(nodes[str(self.t_invoice.id)]["cases"], 2)
        edges = {(e["source"], e["target"]): e for e in data["map"]["edges"]}
        edge = edges[(str(self.t_invoice.id), str(self.t_delivery.id))]
        self.assertEqual(edge["count"], 2)
        self.assertAlmostEqual(edge["median"], 86400.0)
        self.assertEqual(sum(s["count"] for s in data["map"]["starts"]), 2)
        self.assertEqual(sum(e["count"] for e in data["map"]["ends"]), 2)

    # ------------------------------------------------------------------ CA7
    def test_ca7_bottleneck_driver(self):
        """CA7: transitions by waiting time, with the attribute value adding most waiting."""
        for i in range(3):
            self._full_case(f"TPM6{i}", user=self.user_a, invoice_day=1, delivery_day=2, close_day=4)
        for i in range(3):
            self._full_case(f"TPM7{i}", user=self.user_b, invoice_day=1, delivery_day=8, contact_day=9, close_day=10)
        self.process.action_mining_extract()
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        bottlenecks = data["bottlenecks"]
        waits = [b["waiting"] for b in bottlenecks]
        self.assertEqual(waits, sorted(waits, reverse=True))
        item = next(
            b for b in bottlenecks if (b["source"], b["target"]) == (str(self.t_invoice.id), str(self.t_delivery.id))
        )
        self.assertTrue(item["driver"])
        self.assertEqual(item["driver"]["value"], self.user_b.display_name)
        self.assertGreater(item["driver"]["pct"], 0)

    # ------------------------------------------------------------------ CA8 / CA8b
    def test_ca8_conformance(self):
        """CA8: conformant / skipped / wrong order / rework / unexpected end."""
        ok = self._full_case("TPM80")
        skipped = self._full_case("TPM81", contact_day=None)
        wrong = self._full_case("TPM82", invoice_day=3, delivery_day=1, contact_day=1)
        rework = self._full_case("TPM83")
        self._track(rework, "Invoice", T0 + timedelta(days=3, hours=1))
        self.process.action_mining_extract()
        self.assertTrue(self._case(ok).conformant)
        self.assertTrue(self._case(skipped).dev_skipped)
        self.assertIn("Contact added", self._case(skipped).deviation)
        self.assertTrue(self._case(wrong).dev_wrong_order)
        self.assertTrue(self._case(rework).dev_rework)
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        types = {t["field"]: t["cases"] for t in data["conformance"]["types"]}
        self.assertEqual(types["dev_skipped"], 1)
        self.assertEqual(types["dev_rework"], 1)
        self.assertTrue(data["conformance"]["deviations"])

    def test_ca8_unexpected_end(self):
        """CA8: a closed case ending outside the last reference stage is an unexpected end."""
        self.process.end_transaction_ids = [(4, self.t_delivery.id)]
        company = self._full_case("TPM84", contact_day=1, delivery_day=3, close_day=None)
        self.process.action_mining_extract()
        case = self._case(company)
        self.assertEqual(case.state, "closed")
        self.assertTrue(case.dev_unexpected_end)

    def test_ca8b_parallel_and_optional(self):
        """CA8b: parallel steps in any order stay conformant; optional steps may be skipped."""
        either = self._full_case("TPM85", contact_day=2, delivery_day=2.5)
        reverse = self._full_case("TPM86", contact_day=2, delivery_day=1.5)
        no_invoice = self._company("TPM87")
        self._track(no_invoice, "Delivery", T0 + timedelta(days=2))
        self._contact(no_invoice, 2.5)
        self._close(no_invoice, 4)
        self.steps.filtered(lambda s: s.transaction_id == self.t_invoice).mining_optional = True
        self.process.action_mining_extract()
        self.assertTrue(self._case(either).conformant, self._case(either).deviation)
        self.assertTrue(self._case(reverse).conformant, self._case(reverse).deviation)
        self.assertTrue(self._case(no_invoice).conformant, self._case(no_invoice).deviation)
        # without the parallel group, the reverse order is a deviation
        self.steps.mining_parallel_group = False
        self.process.action_mining_extract()
        self.assertFalse(
            self._case(either).conformant and self._case(reverse).conformant,
            "one of the two orders must deviate from a strict sequence",
        )

    # ------------------------------------------------------------------ CA9
    def test_ca9_sla(self):
        """CA9: SLA measured, breached and the list of breached cases with responsible."""
        fast = self._full_case("TPM90", invoice_day=1, contact_day=2, close_day=3)
        slow = self._full_case("TPM91", invoice_day=1, close_day=9, user=self.user_b)
        self.process.action_mining_extract()
        self.assertFalse(self._case(fast).sla_breached)
        self.assertTrue(self._case(slow).sla_breached)
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        sla = data["sla"]["slas"][0]
        self.assertEqual(sla["measured"], 2)
        self.assertEqual(sla["breached"], 1)
        self.assertEqual(sla["breached_pct"], 50.0)
        breached = data["sla"]["breached_cases"]
        self.assertEqual(len(breached), 1)
        self.assertEqual(breached[0]["user"], self.user_b.name)
        self.assertEqual(breached[0]["sla"], "Invoice to close")
        self.assertTrue(data["sla"]["weeks"])

    # ------------------------------------------------------------------ CA10
    def test_ca10_trend(self):
        """CA10: weekly median throughput of closed cases."""
        self._full_case("TPM100", close_day=4)
        self._full_case("TPM101", close_day=12)
        self.process.action_mining_extract()
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        self.assertEqual(sum(w["closed"] for w in data["trend"]), 2)
        self.assertEqual(len(data["trend"]), 2)

    # ------------------------------------------------------------------ CA11
    def test_ca11_incremental_and_reset(self):
        """CA11: incremental update adds only new events; Reset Data clears the process."""
        first = self._full_case("TPM110", close_day=None)
        self.process.action_mining_extract()
        case = self._case(first)
        events_before = case.event_ids.ids
        # the watermarks keep a one-hour margin: on a fresh database no message is older than an
        # hour, so the message watermark may stay 0 and the next run re-reads everything
        self.assertTrue(self.process.mining_last_extraction)
        self.assertTrue(self.process.mining_watermark_date)
        self.assertLess(self.process.mining_watermark_date, self.process.mining_last_extraction)
        # nothing new: idempotent
        self.process.action_mining_update()
        self.assertEqual(case.event_ids.ids, events_before)
        # a new change after the watermark
        self._track(first, "Invoice", T0 + timedelta(days=6))
        second = self._company("TPM111")
        self._track(second, "Invoice", T0 + timedelta(days=1))
        self.process.action_mining_update()
        self.assertEqual(len(case.event_ids), len(events_before) + 1)
        self.assertTrue(self._case(second))
        self.assertTrue(set(events_before) <= set(case.event_ids.ids))
        # Reset Data
        self.process.action_mining_reset()
        self.assertEqual(self.process.mining_case_count, 0)
        self.assertEqual(self.process.mining_event_count, 0)
        self.assertFalse(self.process.mining_watermark_message_id)
        self.assertEqual(self.process.mining_variant_count, 0)

    def test_ca11_cron(self):
        """CA11: the hourly scheduled action updates only processes with auto update."""
        company = self._full_case("TPM112")
        self.env["business.process"]._cron_mining_update()
        self.assertFalse(self._case(company))
        self.process.mining_auto_update = True
        self.env["business.process"]._cron_mining_update()
        self.assertTrue(self._case(company))

    def test_ca11_date_rule_replaced(self):
        """CA11: a date rule replaces its previous event when the date changes."""
        company = self._full_case("TPM113", close_day=4)
        self.process.action_mining_extract()
        closer = self.env["business.process"].search([("customer_id", "=", company.id)])
        closer.date_end_bbp = (T0 + timedelta(days=6)).date()
        self.process.action_mining_update()
        closes = self._case(company).event_ids.filtered(lambda e: e.transaction_id == self.t_closed)
        self.assertEqual(len(closes), 1)
        self.assertEqual(closes.date.date(), (T0 + timedelta(days=6)).date())

    # ------------------------------------------------------------------ CA12
    def test_ca12_filters(self):
        """CA12: date, state, categorical and numeric attributes, SLA only."""
        a = self._full_case("TPM120", user=self.user_a, country=self.ro)
        b = self._full_case("TPM121", user=self.user_b, country=self.ie, close_day=None)
        b.color = 5
        self.process.action_mining_extract()
        Process = self.env["business.process"]
        base = {"process_id": self.process.id}
        self.assertEqual(Process.get_mining_explorer_data({**base, "state": "closed"})["kpi"]["cases"], 1)
        by_country = Process.get_mining_explorer_data(
            {**base, "attributes": {str(self.attr_country.id): self.ie.display_name}}
        )
        self.assertEqual(by_country["kpi"]["cases"], 1)
        by_color = Process.get_mining_explorer_data({**base, "attributes": {str(self.attr_color.id): ["3", ""]}})
        self.assertEqual(by_color["kpi"]["cases"], 1)
        self.assertEqual(
            Process.get_mining_explorer_data({**base, "date_from": "2030-01-01"})["kpi"]["cases"],
            0,
        )
        self.assertEqual(Process.get_mining_explorer_data({**base, "sla_only": True})["kpi"]["cases"], 1)
        options = {o["id"]: o for o in by_country["filter_options"]}
        self.assertIn(self.ro.display_name, options[self.attr_country.id]["values"])
        self.assertTrue(a)

    # ------------------------------------------------------------------ edge cases
    def test_config_errors(self):
        """Extraction refuses a process without case model or without rules."""
        process = self.env["business.process"].create(
            {"name": "Empty", "project_id": self.project.id, "area_id": self.area.id}
        )
        with self.assertRaises(UserError):
            process.action_mining_extract()
        process.case_model_id = self.env["ir.model"]._get("res.users")
        with self.assertRaises(UserError):
            process.action_mining_extract()

    def test_multi_company_rule(self):
        """Cases of another company are hidden from a user without that company."""
        other_company = self.env["res.company"].create({"name": "TPM Other Co"})
        company = self._full_case("TPM130", company_id=other_company.id)
        self.process.action_mining_extract()
        case = self._case(company)
        self.assertEqual(case.company_id, other_company)
        user = self.env["res.users"].create(
            {
                "name": "PM viewer",
                "login": "pm_viewer",
                "group_ids": [(6, 0, [self.env.ref("deltatech_business_process.group_business_end_user").id])],
            }
        )
        visible = self.env["business.process.case"].with_user(user).search([("process_id", "=", self.process.id)])
        self.assertNotIn(case, visible)
        for model in ("business.process.case.attribute", "business.process.case.sla"):
            hidden = self.env[model].search([("case_id", "=", case.id)])
            self.assertFalse(hidden & self.env[model].with_user(user).search([("case_id", "=", case.id)]))
        # the mining actions are reserved to business admins, also through RPC
        for method in (
            "action_mining_extract",
            "action_mining_update",
            "action_mining_reset",
            "action_mining_test_rules",
        ):
            with self.assertRaises(AccessError):
                getattr(self.process.with_user(user), method)()
        # the explorer filter values come only from the visible cases
        self.attr_user.process_id = self.process
        data = self.env["business.process"].with_user(user).get_mining_explorer_data({"process_id": self.process.id})
        values = {v for o in data["filter_options"] for v in o["values"]}
        self.assertNotIn(self.ro.display_name, values)

    def test_explorer_without_process(self):
        """The explorer answers even when no process is configured for the filters."""
        data = self.env["business.process"].get_mining_explorer_data({"process_id": self.process.id})
        self.assertEqual(data["kpi"]["cases"], 0)
        self.assertEqual(data["map"]["nodes"], [])
        action = self.process.action_mining_open_explorer()
        self.assertEqual(action["tag"], "deltatech_business_process_mining.explorer")

    def test_library_loader(self):
        """The process library imports the mining configuration of a process.json."""
        data = {
            "code": "TPM-LIB",
            "name": "Library partner process",
            "area": "PM area",
            "steps": [{"name": "Create", "sequence": 10}, {"name": "Close", "sequence": 20}],
            "mining": {
                "case_model": "res.partner",
                "end_transactions": ["TPM-LIB-CLS"],
                "transactions": [
                    {"code": "TPM-LIB-CRE", "name": "Lib created", "rules": [{"model": "res.partner"}]},
                    {
                        "code": "TPM-LIB-CLS",
                        "name": "Lib closed",
                        "rules": [{"model": "res.partner", "rule_type": "date", "field": "write_date"}],
                    },
                    {"code": "TPM-LIB-X", "name": "Missing model", "rules": [{"model": "no.such.model"}]},
                ],
                "steps": {
                    "Create": {"transaction": "TPM-LIB-CRE"},
                    "Close": {"transaction": "TPM-LIB-CLS", "optional": True},
                },
                "attributes": [
                    {"name": "Country", "field_path": "country_id"},
                    {"name": "Bad", "field_path": "no_such_field"},
                ],
                "slas": [{"name": "Create to close", "from": "TPM-LIB-CRE", "to": "TPM-LIB-CLS", "limit_days": 2}],
            },
        }
        process = self.env["business.process.library"]._load_process(data, project=self.process.project_id)
        self.assertEqual(process.case_model_id.model, "res.partner")
        self.assertEqual(process.end_transaction_ids.code, "TPM-LIB-CLS")
        self.assertEqual(process.attribute_ids.mapped("name"), ["Country"])
        self.assertEqual(len(process.sla_ids), 1)
        close = process.step_ids.filtered(lambda s: s.name == "Close")
        self.assertTrue(close.mining_optional)
        self.assertEqual(len(process._mining_rules()), 2)
        missing = self.env["business.transaction"].search([("code", "=", "TPM-LIB-X")])
        self.assertFalse(missing.event_rule_ids)

    def test_library_entries_shipped(self):
        """The module ships the four predefined processes in its processes/ folder."""
        codes = {p.get("code") for p in self.env["business.process.library"].available_processes()}
        self.assertTrue({"PM-O2C", "PM-P2P", "PM-BILL", "PM-DLV"} <= codes)
