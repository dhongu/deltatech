1. Go to *Point of Sale > Configuration > Settings* and select the register in the
   *Point of Sale* field at the top. The setting is per register.
2. In the *PoS Interface* section, under *Product Stock*, tick *Show stock* and *Show price*
   (both are ticked by default) and choose the *Quantity shown*:
   - *On hand* (default): the physical stock of the register's warehouse;
   - *Available*: the stock minus everything already reserved for other operations
     (deliveries, internal transfers, manufacturing) that has not left the warehouse yet. Use
     it where the picking is validated by the warehouse, not at the till.

   *Refuse payment without stock* is unticked by default. Tick it only for the registers that
   must not sell more than what is in stock (see step 6).

   Save, and reload the register page if a session is already open.

   ![Product Stock block in the Point of Sale settings, with Show stock, Show price, Refuse payment without stock and Quantity shown](static/description/en/01_setari_stoc.png)

3. Open the register. Each product card shows a badge with the price (in yellow) and, for
   products that track inventory, the quantity in stock. Products with nothing left show the
   quantity in red. The badge follows stock changes live: receipts, transfers, inventory
   adjustments and, with *Update quantities in stock* set to real time (the default), the sales
   of every register.

   ![Product cards in the register with the price and stock badge, one product out of stock with its quantity highlighted in colour](static/description/en/02_pos_badge_stoc_pret.png)

4. Adding a product with no stock left raises a warning, "*product* is out of stock.". The
   sale is not blocked: the product goes on the order as usual. The warning compares the badge
   with zero; the quantities already on the current order are not subtracted.

   ![Warning shown when a product without stock is added to the order](static/description/en/03_pos_avertizare_fara_stoc.png)

5. On a register set to *Available*, the badge subtracts the reservations: 25 kg on hand with
   5 kg reserved for a delivery shows 20.

   ![Register set to Available: the coffee badge shows 20, the stock on hand minus a 5 kg reservation](static/description/en/04_pos_cantitate_disponibila.png)

6. On a register with *Refuse payment without stock*, press *Payment* as usual. The server checks
   the stock and, if it is not enough, the payment does not open: the register lists each
   product with the quantity on the order and the quantity left. Correct the order and press
   *Payment* again. The same check runs again when the payment is validated and before a payment
   request is sent to a card terminal, because another register may have sold the goods in the
   meantime. The fast payment buttons do the same check.

   ![Payment refused: the list shows 4 pieces of chocolate on the order and 3 left in stock](static/description/en/05_pos_plata_refuzata.png)

How the check of the payment works:

- It reads the source location of the register's *Operation Type*, with its sub-locations. It uses
  the stock on hand or the available quantity, as chosen in *Quantity shown*.
- It adds up the lines of the same product. Returned quantities are subtracted, if
  the returns of the register go to the same location.
- For a kit, it checks the components. Products without *Track Inventory*, services and the lines of
  repair orders are not checked.
- If the stock is updated at the closing of the session, the paid orders of the open sessions are
  subtracted too.
- **Without a connection to the server the sale is not blocked.** If the server gives an error or no
  answer in 5 seconds, the register shows "The stock could not be checked on the server. The sale goes on without
  it." and continues.
- An order with a card, QR code or online payment already collected, even in part, is never refused.
- For products tracked by lot or serial number, the total is checked, not each lot.
- Orders paid by the customer at a kiosk or on a phone (Self Order) are not checked.
- Orders with *Ship Later* are checked like all the others, in the source location of the register.
  With *On hand*, the reservations are not subtracted: choose *Available* if you deliver later or if
  the warehouse validates the deliveries.

The stock shown on the badge is the stock of the register's warehouse: the warehouse of its *Operation Type*,
or the *Warehouse* set under *Allow Ship Later*.
