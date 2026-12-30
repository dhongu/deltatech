Use this module to keep incoming emails that have no destination and to move messages between records.

The *Mail Routing: User* access right and two settings control the module. The administrator has the access right
from the installation.

![General Settings, Discuss section: Keep Emails without a Destination (1) and Keep Emails Sent to the Catchall (2) are ticked](static/description/en/01_setari.png)

**Step 1 — Open the list**

1. Open *Discuss > Mail Routing > Unassigned Emails*.

The list shows the new emails. The *Reason* column tells why Odoo kept each email.

![Unassigned Emails list with four new emails: From (1), Subject, To, Contact, Reason (2) with No destination or Sent to the catchall address, and Status](static/description/en/02_lista_neatribuite.png)

**Step 2 — Read an email**

1. Open an email.
2. Check the sender, the content and the attachments.

*Ignore* takes the email out of the list of new emails. *Restore* brings it back. To see the ignored emails, remove
the *New* filter.

![A new unassigned email with the Assign (1) and Ignore (2) buttons, the contact Atelier Verde SRL, the original email file and one attachment](static/description/en/03_email_neatribuit.png)

**Step 3 — Assign the email to a record**

1. Press *Assign*. To assign several emails, select them in the list first.
2. Keep *Existing record* and choose the record. Odoo proposes the contact of the sender, if it exists.
3. Press *Assign*.

Odoo opens the record. You need write access to it.

![Assign dialog with Existing record (1), the contact Atelier Verde SRL proposed in Record (2) and the Assign button (3)](static/description/en/04_asistent_atribuire.png)

**Step 4 — Create a new record**

1. In the same dialog, choose *New record*.
2. In *Create*, choose a contact, lead, ticket or task.
3. Press *Assign*.

If you selected several emails, Odoo creates one record for each email. If the sender is already a contact, use
*Existing record*, so that you do not create the contact twice.

The list shows only the applications that are installed. Odoo creates a task without a project and assigns it to you.

![Assign dialog with New record (1) and the Create list open (2), with Lead, Task and Contact](static/description/en/05_asistent_inregistrare_noua.png)

**Step 5 — Check the chatter**

The email is in the chatter of the record, with its attachments. The next answers of the customer arrive on the same
record.

![Contact Atelier Verde SRL with the assigned email and its attachment in the chatter (1)](static/description/en/06_email_in_chatter.png)

**Step 6 — Move a message**

1. In the chatter, open the menu of the message.
2. Choose *Move to Another Record*.

![Message menu in the chatter with Reply All, Forward, Move to Another Record (1) and Copy Message Link](static/description/en/07_meniu_mesaj.png)

**Step 7 — Choose the destination**

1. In *Move to*, choose the model and the record.
2. Press *Move*.

You need write access to both records.

![Move Messages dialog with the contact Atelier Verde Showroom SRL in Move to (1) and the Move button (2)](static/description/en/08_asistent_mutare.png)

**Step 8 — Check the original record**

The message and its attachments leave the original record. A note with a link stays there.

![Chatter of Atelier Verde SRL with a note that the message was moved, with a link to the new record (1)](static/description/en/09_nota_pe_origine.png)

**Move several messages**

1. Open *Discuss > Mail Routing > Messages*.
2. Select the messages.
3. Press *Move*.

You cannot move system notifications, field changes or Discuss messages.

![Messages list with one message selected and the Move button (1)](static/description/en/10_lista_mesaje.png)
