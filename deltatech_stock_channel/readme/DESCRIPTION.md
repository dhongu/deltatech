A shop, a website, a marketplace and the B2B sales often share one warehouse, and the first confirmed
order takes all the stock. A **stock channel** says which locations each of them can use.

- **Stock channel**: an ordered list of locations. The deliveries of the channel reserve only from
  them, in that order, with the usual removal strategy (FIFO, FEFO...) inside each location.
- **Exclusive locations**: the other channels and the transfers without a channel do not reserve from
  them. This protects, for example, the shelf of a shop.
- **Channel of the order**: from the customer, otherwise from the sales team. It is passed to all the
  transfers of a multi-step delivery and cannot be changed once the order is confirmed.
- **Free stock of the channel** on the quotation lines, with a warning when it does not cover the
  quotation. Optionally, the confirmation is refused.
- **Locked reservations**: only a *Reservation administrator* can cancel the reservation of a
  transfer, and the cancellation is written in its chatter.

Nothing changes until a channel is created.
