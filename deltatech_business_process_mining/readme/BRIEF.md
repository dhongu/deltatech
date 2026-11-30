# Brief: deltatech_business_process_mining

## Request

2026-11-30, Dorin: after analysing the Viyug Infotech "Process Mining" demo
(apps-demo.viyuginfotech.com/odoo/action-1191) and comparing it with
`deltatech_business_process` — „da” to: a new module that extends
`business.transaction` with event-extraction rules, uses the steps of
`business.process.step` as the reference flow and offers an explorer (process map,
variants, bottlenecks with top driver, conformance, SLA, trend).

## Purpose

`deltatech_business_process` documents and tests how a process *should* run during the
implementation, but after go-live nobody can see how it *actually* runs. With this module the
documented process becomes the reference flow: events are extracted from the operational
documents (sales orders, transfers, invoices…), grouped into cases and compared with the
documented steps, so the consultant and the client's manager see deviations, delays and their
drivers on real data.

## Who operates

- Configuration (event rules, attributes, SLAs): the Terrabit consultant —
  group `Business Process / Manager`.
- Explorer (read-only analysis): the client's process owner / manager —
  group `Business Process / User`.

## Scope

- Suite and name: `deltatech`, `deltatech_business_process_mining`, 19.0.
- New module, extension of `deltatech_business_process`.
- `depends`:
  - `deltatech_business_process` — processes, steps, transactions (reference flow);
  - `mail` — event source (`mail.tracking.value`) — already via the base module.
  - No dependency on sale/stock/account: source models are chosen in configuration.
- New models:
  - `business.transaction.event.rule` — source model, rule type (record created / tracked
    field changed / date field), field, new value(s), link path to the case record, domain;
  - `business.process.attribute` — name, field path on the case model, type
    (categorical / numeric);
  - `business.process.sla` — from transaction → to transaction, limit (hours/days);
  - `business.process.case` — one record per case (case model + res_id), start, last event,
    duration, variant, state open/closed, conformance result, attribute values;
  - `business.process.event` — case, transaction, timestamp, source document;
  - `business.process.variant` — ordered transaction sequence, case count.
- Standard models extended:
  - `business.transaction`: `event_rule_ids`;
  - `business.process`: `case_model_id`, `case_domain`, `end_transaction_ids`,
    `attribute_ids`, `sla_ids`, extraction watermark (last `mail.message` id, last date),
    `auto_extract` (cron), extraction log, smart buttons Cases / Variants / Events;
  - `business.process.step`: `mining_optional`, `mining_parallel_group` (D3).
- Bundled JS: `static/lib/dagre` (MIT) for the map layout (D2).

## Flow

1. On a business process (already documented with steps), the consultant sets the case model
   (e.g. Sales Order) and the end transactions.
2. On each transaction used by the steps, the consultant adds event rules
   (e.g. "Order Confirmed" = Sales Order, tracked field `state` → `sale`).
3. On the process, the consultant adds attributes and SLAs.
4. The consultant presses **Test Rules** and sees, per rule, how many events it would produce.
5. The consultant presses **Extract Events**; cases, events and variants are built.
6. The manager opens **Process Explorer**, selects the process and a date range and browses the
   tabs: Map, Variants, Bottlenecks, Conformance, SLA, Trend.
7. A click on a variant filters the map and the KPIs; in Conformance and SLA, *View cases*, a
   deviation or a breached case opens the list of its cases. *(updated during implementation: the
   map and the bottlenecks have no drill-down in v1)*
8. The hourly cron (if enabled) adds only new events (incremental).

## Acceptance criteria

- **CA1:** On a transaction, a rule "Sales Order / tracked field changed / state / sale" →
  **Test Rules** on the process shows the number of confirmed orders in the database.
- **CA2:** After **Extract Events** on a process with case model Sales Order, the Cases list
  shows one case per sales order matching the case domain, with start date = first event and
  the events in chronological order on the case form.
- **CA3:** An event from a related document (delivery, invoice) is attached to the right case
  through the link path (e.g. `sale_id`, `invoice_line_ids.sale_line_ids.order_id`); a document
  linked to two orders produces an event on both cases.
- **CA4:** A case is *closed* when its last event is one of the process's end transactions,
  otherwise *open*; the Explorer KPI row shows cases, open/closed, median and average throughput
  of closed cases.
- **CA5:** Variants tab lists the distinct transaction sequences with case count, share and
  median duration; clicking a variant filters the map and the KPIs to its cases.
- **CA6:** Map tab shows the transactions as nodes and the transitions as edges with frequency
  or median duration; the "top % paths" slider hides the rarest transitions.
- **CA7:** Bottlenecks tab lists transitions ordered by total waiting time (cases × median),
  with P90 and the attribute value that adds the most waiting time ("top driver", +x% vs median).
- **CA8:** Conformance tab: the reference flow is the sequence of the process steps' transactions
  (by step sequence); each case is classified conformant / skipped step / wrong order /
  rework loop / unexpected end, and the deviation list opens the affected cases.
- **CA8b:** Two steps with the same `mining_parallel_group` (e.g. Delivered, Invoice Created)
  occurring in either order → the case stays conformant; a missing step marked
  `mining_optional` → no "skipped step" deviation.
- **CA9:** SLA tab: for each SLA, measured cases, breached count and %, median; list of breached
  cases with elapsed time and responsible (`user_id` of the case record when it exists).
- **CA10:** Trend tab shows the weekly median throughput of closed cases and the closed-case
  count.
- **CA11:** With the hourly update enabled, a sales order confirmed after the last extraction
  appears in its case after the cron runs, without rebuilding the other cases; **Reset Data**
  deletes cases, events and variants of the process only.
- **CA12:** Filters (date range, open/closed, each categorical attribute, numeric attribute
  range, "only SLA breached") change all tabs and KPIs consistently.

## Edge cases

- Multi-company: a case belongs to the company of its case record; the Explorer shows only the
  user's allowed companies (record rule on case/event with `company_ids`).
- Cancelled / reset documents: the cancel and reset-to-draft transitions are ordinary events
  (they appear as rework loops / unexpected end), not deleted.
- Deleted source document: its events stay on the case with an empty source reference.
- Tracked field without tracking history (field not tracked before install): no events — the
  rule test shows 0 and a warning that the field is not tracked.
- Link path that resolves to nothing: the event is skipped and counted in the extraction log.
- Extract pressed twice: idempotent — the same events are not duplicated.
- Large databases: extraction in batches with commit per batch; the explorer computes
  aggregates in SQL, not in Python over all events.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Suite | `deltatech` | Same suite as `deltatech_business_process`. |
| Rules on transaction, not on process | `business.transaction.event.rule` | A transaction ("Confirm sales order") is shared by many processes; the rule is defined once. |
| Reference flow | Steps of the process, ordered by `sequence`, mapped through `transaction_id` | Reuses the documented design; no second flow to maintain. Steps without transaction are ignored. |
| Event sources | record creation (`create_date`), `mail.tracking.value`, date fields | Same as the reference demo; no new tracking infrastructure. |
| Incremental watermark | last processed `mail.message` id + last `create_date`/date value | Cheap and restartable. |
| Cases/events stored, not computed on the fly | stored models | Explorer must be fast; extraction runs in the background. |
| Variants of the reference demo's predefined processes (O2C, P2P, Bill, Delivery) | shipped as **process library** entries (`processes/` folder) | The base module already imports processes from a library; no hard dependency on sale/purchase/stock/account. *(presumed)* |
| Background execution | Odoo cron with batches, no `deltatech_background_job` | Avoids a cross-suite dependency (bitshop). *(presumed)* |
| D1 — Where it runs | In the **client's database**; the documented process arrives there by the existing JSON export/import or the process library | The data is in the client DB; remote mining would need credentials, latency and a sync layer. (Dorin, 2026-11-30) |
| D2 — Explorer v1 | Full OWL explorer, all six tabs; the map laid out with **dagre** (MIT), bundled in `static/lib` | The map and the top driver are what sells the module. (Dorin, 2026-11-30) |
| D3 — Reference flow | `business.process.step` gets `mining_optional` (Boolean) and `mining_parallel_group` (Char); steps in the same group may occur in any order, optional steps may be skipped without a deviation | Otherwise "invoice before delivery" and similar real variants show false deviations. (Dorin, 2026-11-30) |
| D4 — Distribution | Published on Odoo Apps, priced with the `deltatech` pricing tier | No native process mining for Community; the competitor sells it. (Dorin, 2026-11-30) |

## Open decisions

None.

## Out of scope

- Predictive analytics / AI recommendations ("which case will breach the SLA").
- Automatic discovery of the reference flow from data (only the documented steps are used).
- Event sources other than creation, tracking and date fields (e.g. auditlog, `stock.move`
  lines, website visits).
- Mining across several databases or companies in one map.
- Alerts / activities when an SLA is breached (possible v2, via `mail.activity`).
- Social network / handover-of-work analysis between users.
