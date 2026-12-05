## 19.0.1.0.4 (2026-12-05)

- Fixed PURSTOCK-001: a duplicated replenishment order kept the replenishment flag, so the copy
  (a manual order) received the next replenishment lines. The flag is no longer copied.
- At installation, the draft orders that already hold replenishment lines are flagged, so the
  replenishment keeps completing them instead of opening new orders (#4547).

## 19.0.1.0.3 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.1 (2026-07-29)

- Reuse an existing reordering rule in the tests: `deltatech_auto_reorder_rule` creates one on every
  new product, and only one rule is allowed per product, location and company, so creating another
  one broke the tests when both modules are installed.

## 19.0.1.0.0 (2026-07-29)

- Port of the module from 18.0. The `from_replenishment` flag on `purchase.order` and the
  `stock.rule._make_po_get_domain` override keep replenishment purchase orders separate from the
  ones a buyer creates manually.
- On 19.0 the core grouping of replenishment needs is driven by `res.partner.group_rfq`. With
  `group_rfq = Always` a procurement would otherwise be merged into any draft purchase order of
  the vendor, including manual ones — this module prevents that.
- Added tests covering the flag on generated orders, the merge between successive replenishments
  and the isolation from manual draft orders.
