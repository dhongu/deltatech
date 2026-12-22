## 20.0.1.1.4 (2026-12-22)

- Tests: the HTTP test also passes when a password policy is installed in the same database.

## 20.0.1.1.3 (2026-12-17)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.
- Docs: screenshots of the flow in the consultant sheet.

## 20.0.1.1.2 (2026-10-22)

- Listed on Odoo Apps as *PRN Report* (was *Raport PRN*). The technical name `deltatech_report_prn` does not change.

## 19.0.1.1.1

- Own module icon, instead of the generic gears it had.

## 19.0.1.1.0

- Refactor the `qweb-prn` report handler and export `buildPrnUrl` so a
  companion module can intercept the report (with a lower handler sequence) and
  print through **Zebra Browser Print**, falling back to the legacy `.prn`
  download handled here. No functional change to the legacy flow.
- The whole Zebra Browser Print feature (the SDK, the enable switch and the
  print logic) lives in a separate companion module; this module stays free of
  any proprietary code and any Browser Print dependency.
