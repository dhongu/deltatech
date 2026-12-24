## Using the Validation Date

1. Open **Manufacturing > Operations > Manufacturing Orders** and select or create
   a manufacturing order. Confirm it and set the quantity produced. The
   **Validation Date** field, above **Responsible**, is empty.

![Confirmed manufacturing order with 6 of 10 shelves produced: the Validation Date field is empty and the Produce button is highlighted](static/description/en/01_comanda_confirmata.png)

2. Click **Produce** to finish the order. If less than the initial demand was
   produced, Odoo first asks whether to create a backorder. If you click
   **Discard**, the order stays unfinished and the **Validation Date** stays empty.

![Dialog You produced less than the initial demand, with the buttons Create Backorder (highlighted), Close Production and Discard](static/description/en/02_intrebare_restanta.png)

3. When the order becomes **Done**, the **Validation Date** is set to today's date,
   in the user's timezone. The field is read-only on the form.

   After **Create Backorder**, Odoo opens the backorder; go back to the finished
   order with the **Backorders** button.

![Done manufacturing order for 6 shelves, with the Validation Date set](static/description/en/03_comanda_efectuata.png)

4. The backorder gets its own **Validation Date** when it is finished; until then
   the field is empty.

![Confirmed backorder for the remaining 4 shelves, with an empty Validation Date](static/description/en/04_restanta_fara_data.png)

Duplicating a done order copies its **Validation Date** to the new order, and
**Set to In Progress** keeps the old date; it is
rewritten when the order is finished.
