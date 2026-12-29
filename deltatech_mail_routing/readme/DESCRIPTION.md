An incoming email for which Odoo finds no destination is lost: when it is sent only to the catchall address it is
returned to the customer, and when no alias matches it appears only in the server log. A message which arrived on the
wrong record cannot be moved either.

This module keeps those emails and lets the users send them, and any other message, to the right place.

- **Unassigned emails**: a list with the sender, the recipients, the content, the attachments and the original email.
- **Assign** an email to any record with a chatter, or create a contact, lead, ticket or task from it, when the
  application is installed. The email keeps its author, attachments and identifier, so the next answers of the customer
  arrive on the same record.
- **The contact of the sender** is proposed when it already exists.
- **Ignore and restore**, for newsletters and spam.
- **Move a message** to another record, from the menu of the message or for several messages at once. The attachments
  follow it and a note with a link stays on the original record.
- **Messages**: all the emails, comments and notes the user can read, with search and grouping by model, author and date.

Bounces, answers, aliases and the default model of the incoming mail servers work as before.
