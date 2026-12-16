**Deliver an order**

1. Confirm the quotation. Its delivery is created and the order is **Not Delivered**.

   ![Quotation S00301 with the Confirm button](static/description/en/01_confirmare_comanda.png)

2. On the delivery, set the quantity that ships and click **Validate**.

   ![Delivery of order S00302: demand 10, quantity 6, with the Validate button](static/description/en/02_validare_livrare.png)

3. When less than the demand ships, **Create Backorder** keeps the rest to deliver and the order
   becomes **Partially Delivered**.

   ![Create Backorder dialog](static/description/en/03_livrare_restanta.png)

**Follow the delivery status**

1. The **Delivery Status** column shows by default in the sales orders: blue for not delivered or
   started, orange for partially delivered, green for fully delivered and red for cancelled.

   ![Sales Orders list with the Delivery Status column](static/description/en/04_lista_comenzi.png)

2. The same column shows in the quotations. A quotation that is not confirmed has no delivery status.

   ![Quotations list with the Delivery Status column](static/description/en/05_lista_oferte.png)

3. The **Delivery in Progress** filter lists the orders still to deliver. **Partially Delivered** and
   **Fully Delivered** are separate filters.

   ![Sales Orders list with the Delivery in Progress filter](static/description/en/06_filtru_livrare_in_curs.png)

4. **Group By → Delivery Status** splits the orders by status, cancelled deliveries included.

   ![Sales Orders list grouped by Delivery Status](static/description/en/07_grupare_stare_livrare.png)

5. Each change of the status is logged in the chatter of the order, with its date and user.

   ![Order S00304 with the delivery status changes in the chatter](static/description/en/08_istoric_stare_livrare.png)
