## 20.0.2.0.10 (2026-12-21)

- [FIX] The purchase order lines generated from a vendor bill keep the analytic distribution of the bill lines. With a
  mandatory analytic plan, the order confirmation (and so the bill posting) no longer fails with *One or more lines
  require a 100% analytic distribution* (#4206). Consultant sheet, description and usage guide updated.

## 20.0.2.0.9 (2026-12-17)

- [FIX] When a vendor bill adds its unmatched products to an existing purchase order in another currency, the unit
  price is converted from the bill currency to the order currency at the bill date (EUR 100 becomes USD 50 at a 2:1
  rate, not USD 100) (#4130). Consultant sheet (steps 2-3, checks), description and usage guide updated.

## 20.0.2.0.8 (2026-12-17)

- [FIX] The purchase order generated from a vendor bill takes the tax mode of the bill (prices tax included or tax
  excluded). A tax-included bill of 121 (100 + 21 VAT) no longer becomes an order of 146.41. Adding lines to an
  existing linked order with a different tax mode is blocked (#4129). Consultant sheet updated (steps 2-3,
  checks and error messages).

## 20.0.2.0.7 (2026-12-16)

- [FIX] Port of 19.0.2.0.9: confirming a partially matched vendor bill no longer adds again, on the linked purchase
  order, a product that is already ordered. The bill stays in draft and the message lists the products to match. A
  product whose order line is already fully billed through the same bill (e.g. free goods) is still added as a new line.

## 20.0.2.0.6 (2026-12-03)

- Port of 19.0.2.0.6: the purchase order generated from a vendor bill takes the company of the bill, not the active company (#3539).
- Consultant sheet (`FISA_CONSULTANT.md`), usage guide with screenshots and demo GIF added; screenshot tests added (#3539).

## 20.0.2.0.5 (2026-11-06)

- Port of 19.0.2.0.4: the discount of the bill line is copied to the purchase order
  line generated from the bill (5 x 100 with 10% discount is 450 on the order, not 500).
  The limitation is removed from the description.

## 20.0.2.0.4 (2026-11-03)

- Description rewritten from the code: the purchase order created from the bill stays a request
  for quotation and must be confirmed before the bill can be posted; it is not confirmed
  automatically.
- Documented the return transfer created for negative purchase lines and the limitations (credit
  notes, regular orders, discount not copied to the purchase order).
- Summary typo fixed; banner corrected.

## 20.0.2.0.3 (2026-10-08)

- Returns to the vendor from negative purchase lines: the quantity already returned is now
  subtracted from the requested return (it was added, so raising a return of 5 to 7
  requested 12 more units instead of 2). Port of the 19.0 fix.

## 20.0.2.0.2 (2026-10-01)

- Migration to 20.0, including the automatic receipt fix (RECEIPT-001). Adapted to the
  Odoo 20 API: units of measure on purchase lines and stock moves are `uom_id`, and the
  return picking for negative purchase lines is created explicitly, since
  `purchase.order._prepare_picking()` no longer exists. The return moves now carry the
  unit of measure in which their quantity is expressed.

## 19.0.2.0.2 (2026-10-01)

- Automatic receipt no longer deletes the receipt moves (RECEIPT-001): the ordered quantity is set on each move with a demand and the move is marked as picked, so posting the vendor bill really receives the goods in stock.

## 19.0.2.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
