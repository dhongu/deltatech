1. Activate *Storage Locations* and create the locations.
2. In *Inventory > Configuration > Warehouse Management > Stock Channels*, create a channel and add its
   locations, in the order in which they are used.
   - **Exclusive**: nobody else reserves from the location.
   - **Sell Only the Channel Stock**: a quotation is not confirmed when the free stock is not enough. Do
     not use it on channels whose orders are confirmed automatically, such as a website or a
     marketplace connector: the confirmation would stop with an error.

   ![Stock channel with two locations](static/description/en/01_canal_locatii.png)

3. Set the **Stock Channel** on the sales team or on the customer (*Sales & Purchase* tab). The customer
   has priority.

   ![Sales team with a stock channel](static/description/en/02_echipa_canal.png)

4. To lock the reservations, go to *Inventory > Configuration > Settings > Lock Reservations* and choose
   the transfers. Give the *Reservation administrator* role to those who can cancel a reservation.

   ![Lock Reservations setting](static/description/en/06_setare_blocare.png)
