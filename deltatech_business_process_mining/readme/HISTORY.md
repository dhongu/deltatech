## 20.0.1.0.0 (2026-12-04)

- Migration to Odoo 20: multi-company rules as global `ir.access` restrictions, the process
  explorer on Owl 3, `mail_tracking` added to the dependencies (`mail.tracking.value` lives there).

## 19.0.1.0.0 (2026-11-30)

- Initial version: event rules on transactions, case extraction (full and hourly incremental),
  reference flow with optional and parallel steps, Process Explorer (map, variants,
  bottlenecks with top driver, conformance, SLA, trend) and process-library entries for
  Order to Cash, Procure to Pay, Vendor Bill Processing and Delivery.
- Explorer: the tab labels and the status of the breached SLA cases are translatable; consultant
  sheet, screenshots (RO and EN) and demo GIF.
- Review fixes: the hourly update no longer commits inside a savepoint, the explorer filter values
  are limited to the cases visible to the user, company check on cases and events, fewer queries
  when rebuilding cases and when reading the source document names.
- The chatter watermark keeps the same one-hour margin as the date watermark: messages committed
  late by a concurrent transaction are read by the next incremental update.
- The extract, update, test and reset actions check the Business Admin group on the server;
  company rules on the case attributes and SLA lines.
