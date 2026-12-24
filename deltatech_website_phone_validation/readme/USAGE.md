1. In the shop, with a product in the cart, go to checkout. On the **Address** step (**New address**,
   or **Add Address** next to **Delivery address**), the customer fills in the address, selects the
   **Country** and types the **Phone** number as they know it, for example the local number
   `0722 123 456`, then clicks **Confirm**.

   ![Checkout New address form for a customer in Romania: the Phone field (1) holds the local number 0722 123 456 and the Confirm button (2) is in the order summary](static/description/en/01_adresa_numar_local.png)

2. A number that cannot exist for the selected country (here `0722 12`) is refused: the address is
   not saved, the message *The phone number is not valid:* followed by the reason appears above the
   form and the **Phone** field is marked in red.

   ![The same form after Confirm with 0722 12: the red message The phone number is not valid (1) and the Phone field (2) marked as invalid](static/description/en/02_numar_invalid.png)

3. With a valid number the address is saved and the customer is back on the **Address** step, where
   the new address is selected under **Delivery address**.

   ![Address step after saving: the Delivery address list (1), with the new address of Ion Popescu, Cluj-Napoca, selected first](static/description/en/03_adresa_salvata.png)

4. The number is stored in the international format: reopening the address (pencil icon,
   **Edit address**) shows `+40 722 123 456`. The same number is on the delivery contact linked to the
   sales order in the backend.

   ![Edit address form: the Phone field (1) shows +40 722 123 456, the number rewritten in the international format](static/description/en/04_numar_format_international.png)

The number is read for the country selected in the address: a number written with its own prefix
(for example `+373 ...`) keeps that prefix, while a local number of another country is refused.
The same check applies to the address form of the customer portal (*My Account*). Contacts created
or edited in the backend are not checked.
