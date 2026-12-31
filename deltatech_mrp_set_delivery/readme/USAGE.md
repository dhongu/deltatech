1. Go to **Manufacturing > Products > Bills of Materials** and open the Bill of
   Materials of the product sold as a set. Set **BoM Type** to **Kit** and tick
   **Restrict Incomplete Delivery** (the option is shown only for kits). Save.

![Kit Bill of Materials with BoM Type set to Kit and Restrict Incomplete Delivery ticked; the components are one table and four chairs](static/description/en/01_lista_materiale_kit.png)

2. Create and confirm a sales order for the kit product. The **Delivery** button
   opens the delivery order generated for it.

![Confirmed sales order for 2 garden sets, with the Delivery button highlighted](static/description/en/02_comanda_vanzare_set.png)

3. The delivery order contains one line for each component, not the kit itself.
   Set the **Quantity** you actually prepared on each line and click **Validate**.
   In the example, only 6 chairs were found for 2 sets (8 needed).

![Delivery order with 2 tables and only 6 of 8 chairs prepared; the Quantity column and the Validate button are highlighted](static/description/en/03_livrare_componente.png)

4. The first component of the kit gives the number of sets delivered; every other
   component must follow the Bill of Materials ratio. If a component is missing,
   or its quantity breaks the ratio, Odoo shows a "Set delivery restriction"
   message and the delivery stays **Ready**. Click **Close**.

![Invalid Operation dialog: Set delivery restriction, quantity mismatch for the chairs in the delivery for the garden set](static/description/en/04_validare_refuzata.png)

5. Deliver fewer sets, but complete ones (here 1 table and 4 chairs), and click
   **Validate** again. The check passes and Odoo asks whether to create a
   backorder: click **Create Backorder** to keep the second set for later.

![Create Backorder? dialog after validating one complete set, with the Create Backorder button highlighted](static/description/en/05_set_complet_restanta.png)

6. The delivery is **Done** with one complete set; the backorder holds the rest
   and is checked the same way when it is validated.

![Done delivery with 1 table and 4 chairs, one complete garden set](static/description/en/06_livrare_efectuata.png)

When several deliveries are validated together, the errors of all of them are
shown in one message and none of them is validated.
