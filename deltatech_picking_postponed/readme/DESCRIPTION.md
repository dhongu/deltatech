Technical base module that lets a transfer be **postponed**: it stays in *Waiting Another Operation* and cannot be
validated until it is released. It is shared by the modules that hold transfers for a reason of
their own: *Delivery Status* (`deltatech_delivery_status`) postpones deliveries until the payment
is confirmed, *Purchase Price Confirmation Before Receipt* (`deltatech_purchase_price_confirm`)
postpones receipts until the prices of the purchase order are confirmed.

## Features

- **Postponed** checkbox on the transfer, with a *Postponed* ribbon on the form and a *Postponed*
  filter in the list of transfers.
- A postponed transfer that is ready shows **Waiting Another Operation**; **Validate** stops with the message
  *The transfer ... is postponed*.
- **Postponed** checkbox on the operation type: its new transfers are created postponed.
- The system parameter `backorders.postponed` (`True`) postpones the backorders and the transfers
  split off with *Split*.
