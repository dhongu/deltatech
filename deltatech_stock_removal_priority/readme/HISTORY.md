## 19.0.1.0.4 (2026-12-01)

- Consultant sheet (readme/FISA_CONSULTANT.md) with the usage flow and screenshots, plus the
  English usage steps, configuration and demo GIF for the Apps Store page.
- Description aligned with the code: putaway rules menu, exact category matching and the
  excluded locations used by deltatech_putaway_strategy.

## 19.0.1.0.3 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.0.2 (2026-10-01)

- Removal priority is now recomputed when the product category or the location type changes (PRIORITY-001).
- Changing the `stock.removal_priority.default` parameter recomputes the quants that use the default priority.
- Archiving or restoring a putaway rule recomputes the priority of the affected quants (PRIORITY-002).

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
