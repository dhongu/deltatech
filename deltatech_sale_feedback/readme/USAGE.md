1. In **Sales > Configuration > Settings**, section **Invoicing**, tick **Email feedback after sale**.
   The **Email Template Request Feedback** field shows the module's template,
   *Invoice: request feedback*. The option and the template are used by the sending: only the companies with the option ticked are
   processed by the scheduled action, each with its own template.

   ![Sales settings, Invoicing section: Email feedback after sale is ticked and Email Template Request Feedback is set to Invoice: request feedback](static/description/en/01_setari_feedback.png)

2. The delay after the invoice date is the `sale.days_request_feedback` system parameter
   (**Settings > Technical > Parameters > System Parameters**, developer mode), 3 days by default.

   ![System parameter form with Key sale.days_request_feedback and Value 3](static/description/en/02_parametru_zile.png)

3. The **Request Feedback** scheduled action (**Settings > Technical > Automation > Scheduled
   Actions**) runs daily and is inactive at install. Once active, it sends the e-mail for the
   customer invoices dated that many days ago, of the companies with the option ticked.

   ![Request Feedback scheduled action on Journal Entry, run daily by OdooBot, with the Active toggle off and model.cron_request_feedback() in the Code tab](static/description/en/03_actiune_programata.png)

4. To send it by hand, open a customer invoice, click the **Actions** gear and choose
   **Request feedback** (it also works on several invoices selected in the list).

   ![Posted customer invoice INV/2026/00001 for Magazin Exemplu SRL with the Actions menu open and Request feedback highlighted](static/description/en/04_meniu_actiuni_factura.png)

5. The e-mail is the *Invoice: request feedback* template (**Settings > Technical > Email >
   Templates**): per invoice line, the product image, a link to the product page, the quantity and
   the three rating links. Its subject, sender, recipient and language use the `{{ ... }}` syntax and are rendered on sending. Previewing it creates an empty rating on each product shown.
