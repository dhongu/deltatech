1. Activate the developer mode, then go to **Settings → Users & Companies → Users**, open the user, tab
   **Access Rights**, section **Extra Rights**, and check **Can reset account move to draft**. No user has this
   right after installation.

   ![User form in developer mode, Extra Rights section, with Can reset account move to draft checked](static/description/en/01_drept_utilizator.png)

2. A user without the right opens a posted invoice: the buttons **Reset to Draft** and **Cancel Entry** are not
   shown. To correct the invoice, this user issues a credit note or asks an authorized user.

   ![Posted customer invoice opened by a user without the right, without Reset to Draft](static/description/en/02_factura_fara_drept.png)

3. A user with the right sees **Reset to Draft** and the **Cancel Entry** button added by the module.

   ![The same posted invoice opened by an authorized user, with Reset to Draft and Cancel Entry highlighted](static/description/en/03_factura_cu_drept.png)

4. **Reset to Draft** brings the entry back to draft, with the same number, so it can be corrected and confirmed
   again.

   ![Invoice reset to draft, with the Confirm button available again](static/description/en/04_factura_in_ciorna.png)

5. **Cancel Entry** resets a posted entry to draft and cancels it in a single step. The entry keeps its number
   and its reconciliations with payments are removed.

   ![Invoice in the Cancelled state after Cancel Entry](static/description/en/05_factura_anulata.png)

The restriction applies to all journal entries (customer and vendor invoices, credit notes, miscellaneous
entries). A remote call (XML-RPC, JSON-RPC, external API) by a user without the right is refused with the
message *Your user is not allowed to reset journal entries to draft.* Server-side flows that reset an entry as
part of another operation (payment back to draft, bank reconciliation, POS session closing) are not affected.

Limits:

- The lock dates and the secured (hashed) journals of the standard Odoo still apply. With the Romanian
  e-Factura module (`l10n_ro_edi`), the **Reset to Draft** and **Cancel Entry** buttons are hidden on a customer
  invoice sent to or validated by the SPV, even for users with this right.
- For an invoice already sent to the customer, the correction is a credit note, not a reset to draft.
