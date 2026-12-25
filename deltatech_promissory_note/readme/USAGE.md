1. Open *Invoicing > Accounting > Promissory Notes* (with Odoo Enterprise: *Accounting > Accounting >
   Promissory Notes*). The notes are listed by **Due Date**, with their **Status** and the totals of
   **Amount** and **Cashed Amount**. The menu opens the list with the **Not Cashed** filter on;
   remove it, or pick **Cashed** / **Cancelled**, to see the other notes. Further filters
   (**Customer**, **Vendor**) and groupings (Status, Type, Issuer, Beneficiary, Due Date) are
   available.

   ![The list of promissory notes with the default Not Cashed filter, sorted by Due Date (1), with the Status column (2) and the totals at the bottom](static/description/en/01_lista_bilete.png)

2. For a note received from a customer, press **New**, fill in **Series and number** and keep
   **Type** = **Customer**: the company becomes the **Beneficiary**. Choose the customer as
   **Issuer**: **Bank Account Issuer** and **Bank Issuer** take the account number and the bank name
   of the first bank account of the customer (the bank is plain text and can also be typed in).
   **Bank Account Beneficiary** and **Bank Beneficiary** come the same way from the company's bank
   account. Fill in the agreement, due date, amount and currency, check the accounts and banks, then
   save.

   ![A customer note in the Not Cashed state: Type Customer (1), Issuer the customer (2), Beneficiary the company (3), Bank Issuer (4) and the Set Cashed button (5)](static/description/en/02_bilet_client.png)

3. For a note issued to a vendor, choose **Type** = **Vendor**: the company becomes the **Issuer**.
   Choose the vendor as **Beneficiary**; its bank account and bank are filled in the same way.

   ![A vendor note: Type Vendor (1), Issuer the company (2) and Beneficiary the vendor (3)](static/description/en/03_bilet_furnizor.png)

4. When the note is cashed, press **Set Cashed**. **Cashed Amount** and **Cashed Date** are filled in
   with the note amount and today's date when empty; values you entered are kept. If **Last note**
   is ticked, a single message is posted in the chatter for the users of the *Receives BO notifications* group who have access to the
   company of the note, except the user who marks it as cashed, with the due date and the amount formatted in the user's language and
   currency. **Set Not Cashed** reverts a cashed or cancelled note and clears the cashed amount and
   date; **Cancel** cancels a note that is not cashed. Once a note is cashed or cancelled, most
   fields (including **Type** and **Agreement**) are read-only.

   ![The last note of an agreement after Set Cashed: Cashed Amount (1), Last note ticked (2), the status bar on Cashed (3) and the notification in the chatter (4)](static/description/en/04_ultimul_bilet_incasat.png)

The module does not create journal entries: the accounting of the notes is done separately. The
two reports in the **Print** menu print the data of each selected note (*Promissory Note Bill*)
and the list of the selected notes with totals per currency (*Promissory Note Content*). In a
multi-company database the notes are visible only to the users with access to their **Company**.
