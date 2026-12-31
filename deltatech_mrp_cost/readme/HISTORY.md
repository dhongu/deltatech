## 19.0.2.0.13 (2026-12-30)

- Fixed the Romanian translation: spelling of the labels *Net Salary Rate* and *Utility Consumption*.

## 19.0.2.0.12 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.2.0.11 (2026-12-05)

- Fixed MRPCOST-003: the costs and the cost duration given when the manufacturing order is created
  (form, import, another module) were replaced by the values of the bill of materials. The bill of
  materials now only fills the costs left empty.
- *Production Amount* and *Calculate Price* are recomputed in the form when the quantity, the cost
  duration or the costs change (#4551).

## 19.0.2.0.10 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.2.0.9 (2026-10-17)

- Fixed MRPCOST-002: the *Costs* tab of the manufacturing order showed the
  native real duration (computed, in minutes) instead of the duration used by
  the labour and utilities cost formulas. It now shows the editable cost
  duration, in hours.

## 19.0.2.0.8 (2026-10-08)

- Fixed MRPCOST-001: printing the production order of a done manufacturing
  order failed, because the *Finished Products* table and the component
  amounts still read the stock valuation layers removed in Odoo 19. Both now
  use the stock move value.

## 19.0.2.0.7 (2026-09-29)

- Own module icon, instead of the generic gears it had.
