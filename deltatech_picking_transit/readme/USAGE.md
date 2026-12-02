## Two-step transfer with the Create Transfer button

1. In *Inventory > Configuration > Operations Types*, create an internal operation type in the
   sending warehouse, with the transit location as **Destination Location**, and set **Two Step
   Transfer Use** to *Delivery*.

   ![Delivery operation type with Two Step Transfer Use set to Delivery and the transit location as destination](static/description/en/01_tip_operatie_livrare_tranzit.png)

2. In the receiving warehouse, create an internal operation type with the transit location as
   **Source Location** and set **Two Step Transfer Use** to *Reception*.

   ![Reception operation type with Two Step Transfer Use set to Reception and the transit location as source](static/description/en/02_tip_operatie_receptie_tranzit.png)

3. Create an internal transfer (*Inventory > Operations > Transfers > Internal*) with the delivery
   operation type. While it has no **Source Document**, the **Create Transfer** button is shown.

   ![Ready transfer from stock to the transit location, with the Create Transfer button](static/description/en/03_transfer_livrare_buton_creare.png)

4. Click **Create Transfer**, choose the reception **Operation Type** of the receiving warehouse
   and click **Confirm**. Only operation types marked *Reception* can be chosen. Create the
   receiving transfer while the delivery is still *Ready*, before validating it: it then gets the
   demanded quantities.

   ![Create Transfer wizard with the reception operation type of the receiving warehouse selected](static/description/en/04_asistent_creare_transfer.png)

5. The receiving transfer is created and confirmed, from the transit location to the default
   destination of the chosen operation type, with the same products and quantities. Its
   **Contact** is the address of the sending warehouse and the chatter names the delivery. Once
   the delivery is validated, the receiving warehouse validates it when the goods arrive.

   ![Receiving transfer from the transit location to the stock of the receiving warehouse, with the chatter message naming the delivery](static/description/en/05_transfer_receptie_creat.png)

6. Validate the delivery when the goods leave. On the delivery, **Contact** is now the address of
   the receiving warehouse, the chatter names the receiving transfer and the **Create Transfer**
   button is gone. Later changes on the delivery
   are not copied to the receiving transfer.

   ![Done delivery without the Create Transfer button, with the chatter message naming the receiving transfer](static/description/en/06_transfer_livrare_dupa_creare.png)

## Automatic second transfer

7. Check **Auto Second Transfer** on the delivery operation type. The **Create Transfer** button is
   no longer shown for it.

   ![Delivery operation type with Auto Second Transfer checked](static/description/en/07_tip_operatie_automat.png)

8. Set the address of the receiving warehouse as **Contact** of the delivery and click
   **Validate**: the receiving transfer is created with the internal operation type marked
   *Reception* of the warehouse with that address. Deliveries with a **Source Document** are
   validated without a second transfer.

   ![Delivery validated in automatic mode, with the chatter message naming the receiving transfer](static/description/en/08_transfer_automat_validat.png)

9. On a partial delivery whose receiving transfer already exists, the backorder does not create
   another one: the existing receiving transfer holds all the demanded quantities, and the
   backorder chatter names it. The receiving transfer can be validated only with products that
   come from the delivery or its backorders.

   ![Backorder of the delivery, with the chatter message naming the receiving transfer of its products](static/description/en/09_restanta_mesaj_receptie.png)

## Reassign Location (optional)

10. When the system parameter `deltatech_picking_transit.use_sub_locations` is `True`, internal
    transfers show the **Reassign Location** button: on each detailed operation, the source
    location becomes the first location within the source location (the source location itself
    or one of its sublocations) that has the product in stock.

    ![Internal transfer with the Reassign Location button](static/description/en/10_buton_reatribuire_locatie.png)
