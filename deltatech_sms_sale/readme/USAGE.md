## Turning the SMS On

1. Go to **Sales > Configuration > Settings**, section **Quotations & Orders**, next to the online order confirmation options.
2. **SMS Sale Order Post** and **SMS Sale Order Confirm** are ticked by default. Each one needs an **SMS Template**;
   the list only offers templates that apply to **Sales Order**. Untick the message you do not want and click
   **Save**. The options are set per company.

![Sales settings, Quotations & Orders section: SMS Sale Order Post and SMS Sale Order Confirm ticked and highlighted, each with its SMS Template filled in](static/description/en/01_setari_sms_comanda.png)

## Adapting the Text

Open the template with the arrow next to it (or, in developer mode, **Settings > Technical > Phone / SMS > SMS
Templates**). In the **Content** tab, write the message; order fields go between double braces, for example
`{{ object.name }}` for the order number. The message goes out in the language of the customer: write each
language's text with the interface in that language. Without accents, one SMS holds 160 characters. Because of the
braces, the counter under the text always shows UNICODE and more parts than the message really uses; check the real
length with **Preview**.

![SMS template form: Applies to Sales Order and, in the Content tab, the confirmation text with the company name and the order number between double braces, both highlighted](static/description/en/02_sablon_sms_confirmare.png)

## Confirming an Order

1. Make sure the customer has a **Phone** on the contact.
2. Open the quotation and click **Confirm**. The SMS leaves at once; a customer without a phone gets none.

![Quotation in the Quotation stage: the Confirm button and the Customer field highlighted](static/description/en/03_oferta_de_confirmat.png)

3. The SMS shows in the chatter of the order, marked **SMS**, with the exact text sent, in the customer's language
   (Romanian in these screenshots).

![Confirmed sales order: in the chatter, the SMS message with the confirmation text sent to the customer, highlighted](static/description/en/04_comanda_sms_confirmare.png)

When the customer confirms online (signature or payment), Odoo also sends the order confirmation e-mail, so the
customer gets the post SMS, the e-mail and the confirmation SMS.

![Order confirmed online: in the chatter, the post SMS, the confirmation e-mail and the confirmation SMS, with both SMS highlighted](static/description/en/05_comanda_online_doua_sms.png)

## Messages Not Sent

Sent messages are cleaned up automatically. Those that failed stay in **Settings > Technical > Phone / SMS > SMS**
(developer mode) with their **Failure Type**, for example **Insufficient Credit** or **Wrong Number Format**. Fix the
cause, then use **Retry**.

![SMS list: a message to +40733987654 for Andrei Stoica, Failure Type Insufficient Credit, SMS Status Error, with Retry and Cancel](static/description/en/06_lista_sms_eroare.png)
