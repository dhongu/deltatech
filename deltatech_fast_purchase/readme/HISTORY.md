## 19.0.1.0.7 (2026-12-27)

- New Apps Store banner with a 3D scene: one click that receives the goods of the vendor and opens the
  draft bill. No code change.

## 19.0.1.0.6 (2026-12-17)

- Fixed the receipt of a quantity below the rounding of the product unit of measure (for example 1 g of a product kept in kg) when the system parameter `stock.propagate_uom` is `1`: the receipt is validated again. Version 19.0.1.0.5 left it open, with nothing received.

## 19.0.1.0.5 (2026-12-17)

- Removed the unreachable `_set_quantity_done` call from `receipt_to_stock` and the unused, fully commented-out `account_invoice.py`. Fixed a typo in the Romanian translation. No change in behavior.

## 19.0.1.0.4 (2026-12-09)

- "Confirm, Receipt and Bill" now also confirms a request for quotation that was already sent; before, it skipped the confirmation and could create a bill with zero quantities (#3387).
- The action stops with a clear message when the order is waiting for approval, when a receipt cannot be validated or when there is nothing to bill.

## 19.0.1.0.3 (2026-12-08)

- Contact address is now support@terrabit.ro in the manifest (`support`). No code change.

## 19.0.1.0.2 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
