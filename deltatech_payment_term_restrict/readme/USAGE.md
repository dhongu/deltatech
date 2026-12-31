1. Activate the developer mode, then go to **Settings → Users & Companies → Users**, open the user, tab
   **Access Rights**, section **Extra Rights**, and check **Can modify payment terms**. No user has this
   right after installation.

   ![User form in developer mode, Extra Rights section, with Can modify payment terms checked](static/description/en/01_drept_utilizator.png)

2. On the customer form, tab **Sales & Purchase**, a user without the right sees the **Payment Terms** read-only.
   A user with the right can pick another payment term.

   ![Customer form opened by a user without the right: the Payment Terms field is read-only](static/description/en/02_partener_fara_drept.png)

   ![The same customer form opened by an authorized user, with the list of payment terms open](static/description/en/02_partener_cu_drept.png)

3. On a quotation, the payment term comes from the customer. Only an authorized user can change it for this
   order.

   ![Quotation opened by a user without the right: the Payment Terms field is read-only](static/description/en/03_comanda_fara_drept.png)

   ![The same quotation opened by an authorized user, with the list of payment terms open](static/description/en/03_comanda_cu_drept.png)

4. On a draft invoice, a user without the right can change neither the payment term nor the due date. An
   authorized user can pick another payment term, or clear it and set the due date directly.

   ![Draft customer invoice opened by a user without the right: the Payment terms field is read-only](static/description/en/04_factura_fara_drept.png)

   ![The same draft invoice opened by an authorized user, with the list of payment terms open](static/description/en/04_factura_cu_drept.png)

Limits:

- The restriction is applied in the user interface: imports and integrations (external API) can still write the
  payment term.
- The payment term on the vendor form and on purchase orders is not restricted. On vendor bills, the payment
  term and the due date follow the same right as on customer invoices (same form).
