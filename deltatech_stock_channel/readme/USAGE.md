1. On a quotation, the channel comes from the customer or from the sales team and can be changed until the
   confirmation. The lines show the free stock of the channel, and a warning lists the products that are
   not covered.

   ![Quotation with the free stock of the channel and the warning](static/description/en/03_oferta_stoc_canal.png)

2. When the channel sells only its own stock, the confirmation is refused.

   ![Confirmation refused](static/description/en/04_confirmare_refuzata.png)

3. The delivery shows its channel and reserves only from the locations of the channel. What is missing
   stays unreserved, even if there is stock elsewhere.

   ![Delivery reserved from the channel](static/description/en/05_livrare_canal.png)

4. When the reservations are locked, only a *Reservation administrator* can use *Unreserve*.

   ![Unreserve refused on a locked transfer](static/description/en/07_anulare_blocata.png)

**Free stock** is the stock in the locations of the channel, minus what is reserved, plus the internal
transfers already reserved towards them.

**Good to know**

- A transfer that starts directly from an exclusive location, such as the operation type of a shop, is
  not stopped.
- A user can still choose another location by hand in the detailed operations.
- The components of a manufacturing order started by a sales order do not take the channel of the order.
- When a transfer is split by hand, its locked reservation is kept.
- The lock stops the *Unreserve* action of the transfers and of the forecasted report. Cancelling the
  transfer or lowering its quantity still releases the stock.
