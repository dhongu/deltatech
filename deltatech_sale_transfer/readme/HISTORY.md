## 19.0.1.0.6 (2026-12-05)

- Apps Store description: *Auto Confirm Transfer* is on the warehouse form since 19.0.1.0.5; the
  sentence saying the form does not show it is removed. No change in behavior.

## 19.0.1.0.5 (2026-12-05)

- Fixed SALETRANSFER-002: the *Auto Confirm Transfer* option was missing from the warehouse form,
  so the automatic validation of the transfer could not be turned on from the interface (#4548).

## 19.0.1.0.4 (2026-12-04)

- Fixed: stock reserved for other orders was counted as available in the sale warehouse. With 10
  units all reserved for another delivery, a new order for 5 units found no shortage and created no
  transfer. The shortage is now taken from the forecast of the sale warehouse after confirmation
  (it includes the delivery of the order itself and the commitments of other orders), and the
  source warehouse only gives its free stock (before: its physical stock, including reservations).
  Planned receipts in the sale warehouse (e.g. a confirmed purchase) now count as cover and reduce
  the transferred quantity (#3519).

## 19.0.1.0.3 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.2 (2026-10-03)

- Fixed: the transfer request created on sale confirmation mixed the sale line unit with the
  product unit. For 1 Dozen ordered with 6 Units in the sale warehouse it computed 1 - 6, found no
  shortage and created no transfer; in other cases it could request more than the source warehouse
  had. Shortage and source availability are now computed in the product unit and the transfer move
  is created in the product unit (before: in the sale line unit). Repeated lines of the same
  product no longer count the same destination/source stock twice (SALETRANSFER-001). Transfer
  quantities change whenever the sale unit differs from the product unit or a product is repeated.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
