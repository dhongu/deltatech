## 19.0.2.0.9 (2026-12-16)

- [FIX] Confirming a partially matched vendor bill no longer adds again, on the linked purchase order, a product
  that is already ordered. The bill stays in draft and the message lists the products to match. A product whose
  order line is already fully billed through the same bill (e.g. free goods) is still added as a new line.

## 19.0.2.0.8 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.2.0.7 (2026-12-03)

- Consultant sheet (`FISA_CONSULTANT.md`), usage guide with screenshots and demo GIF added; screenshot tests added (#3539).

## 19.0.2.0.6 (2026-12-03)

- [FIX] The purchase order generated from a vendor bill takes the company of the bill, not the active company (#3539).

## 19.0.2.0.5 (2026-11-03)

- Description rewritten from the code: the purchase order created from the bill stays a request for quotation and must be confirmed before the bill can be posted; it is not confirmed automatically.
- Documented the return transfer created for negative purchase lines and the limitations (credit notes, regular orders).
- Summary typo fixed; banner corrected.

## 19.0.2.0.4 (2026-10-12)

- Fixed: the purchase order generated from a vendor bill ignored the discount
  of the bill line, so a line of 5 x 100 with 10% discount appeared on the
  order at 500 instead of 450. The stock cost was already right (90), corrected
  from the bill; only the order amount was wrong. The discount is now copied to
  the purchase order line.

## 19.0.2.0.3 (2026-10-08)

- Fixed RECEIPT-002: recomputing the return moves of a negative purchase line
  failed with `AttributeError` once a stock move existed, because it read
  `product_uom_id` on the stock move (the Odoo 19 field is `product_uom`). The
  quantity already returned was also counted with the wrong sign, so a return
  raised from 5 to 7 would have requested 12 more units instead of 2.
- Fixed RECEIPT-003: with *Propagate units of measure* enabled, a return in a
  purchase unit different from the product unit lost its unit: 2 dozens were
  returned as 2 units. The return move now keeps the unit computed for it.
- Fixed RECEIPT-004: approving several purchase orders together, when one of
  them had a negative line, failed with *Expected singleton*. Each return
  transfer now takes the operation type, location and supplier of its own order.

## 19.0.2.0.2 (2026-10-01)

- Automatic receipt no longer deletes the receipt moves (RECEIPT-001): the ordered quantity is set on each move with a demand and the move is marked as picked, so posting the vendor bill really receives the goods in stock.

## 19.0.2.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
