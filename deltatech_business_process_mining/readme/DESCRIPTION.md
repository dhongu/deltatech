Business Process Mining shows how your documented business processes really run in Odoo.

`deltatech_business_process` describes how a process *should* run: steps, transactions,
tests. This module turns those steps into a **reference flow** and compares it with what
actually happens, using the history Odoo already keeps: record creation, tracked field
changes in the chatter and date fields.

**How it works**

- **Event rules on transactions**: a transaction ("Order Confirmed") is recognised by a rule —
  record created, tracked field changed to a value (e.g. `state` → `sale`) or a date field
  (e.g. `date_done` of a transfer). A link path (e.g. `sale_id`,
  `invoice_line_ids.sale_line_ids.order_id`) attaches events of related documents to the case.
- **Cases**: one record of the case model (sales order, purchase order, vendor bill, transfer…)
  is one case; its events are ordered in time and compared with the reference flow.
- **Incremental extraction**: a full rebuild or an hourly update that reads only the new
  chatter messages and the records changed since the last run.

**Process Explorer**

- KPIs: cases (open / closed), median and average throughput, conformance, SLA breaches,
  rework rate.
- **Process Map**: activities and transitions laid out as a graph, by frequency or by median
  duration, coloured from fast to slow, with a slider to hide the rarest paths.
- **Variants**: the distinct paths, with share and duration; a click filters the map.
- **Bottlenecks**: transitions ranked by total waiting time (cases × median), with P90 and the
  **top driver** — the attribute value (warehouse, salesperson, customer…) that adds the most
  waiting time.
- **Conformance**: skipped activity, wrong order, rework loop and unexpected end, against the
  reference flow. Steps can be **optional** or grouped as **parallel** (any order).
- **SLA**: limits between two activities, breaches per week and the breached cases with
  their responsible.
- **Trend**: weekly median throughput of closed cases.
- Filters on date, open / closed, every attribute and "only SLA breached"; the deviation and
  SLA counts and the breached cases open the list of their cases.

**Process library**

Ready-made configurations for **Order to Cash**, **Procure to Pay**, **Vendor Bill
Processing** and **Delivery** are shipped as process-library entries and imported with the
library of `deltatech_business_process`; rules for applications that are not installed are
skipped.
