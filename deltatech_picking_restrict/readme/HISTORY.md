## 19.0.1.0.4 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.3 (2026-10-17)

- "Restrict done quantities to reserved" now compares the done quantity of each move
  with its demand, in the same unit of measure: a line in dozens no longer blocks a
  correct validation, and a changed quantity is now refused.
- "Restrict new products" now refuses any product added after the transfer was
  confirmed or without demand, whatever its quantity.

## 19.0.1.0.2 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
