## 20.0.0.0.7 (2026-12-22)

- Fix #4572: the outgoing transfer keeps a stored link to the incoming one (**Replacement Transfer**),
  instead of a context key. After **Discard** in the backorder dialog, validating the outgoing transfer
  later from its form also validates the incoming one; the link moves to the backorders, and cancelling
  the outgoing transfer cancels the incoming one.
- The wizard refuses the same product on both sides and a quantity of zero.
- The cost warning shows the amounts formatted in the company currency.
- The operation type is the warehouse's **Internal Transfers** type (also when archived, without
  Storage Locations), not the first internal type by sequence.

## 19.0.0.0.6 (2026-12-06)

- Romanian translation of the wizard (the module had none).
- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.0.0.5 (2026-10-17)

- Fix PRODUCTTRANSFER-002: the wizard now reserves the source product explicitly before validation, so it also works with operation types set to manual or by-date reservation, instead of failing with a zero-quantity transfer error.

## 19.0.0.0.4 (2026-10-09)

- Fix PRODUCTTRANSFER-001: the wizard validates the source leg first and returns the native backorder confirmation when only part of the quantity is available, instead of completing the replacement alone. The replacement leg is validated once the source leg is done, for the quantity actually taken out, and follows the same backorder decision (native `_create_backorder`).

## 19.0.0.0.3 (2026-10-09)

- Description corrected: the source product is taken out of stock and the destination
  product is added, as the wizard actually does.

## 19.0.0.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
