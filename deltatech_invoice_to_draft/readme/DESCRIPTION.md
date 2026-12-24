Features:

- The button "Reset to Draft" on invoices and journal entries is visible only to the users in the group
  "Can reset account move to draft". The group is technical: it is granted from the user form, in developer
  mode, and no user has it after installation.
- A remote call (XML-RPC, JSON-RPC, external API) that resets a posted entry to draft or cancels it is refused
  for users outside the group. Server-side flows that reset an entry as part of another operation (payment back
  to draft, bank reconciliation, POS session closing) are not affected.
- Adds the button "Cancel Entry" on posted entries, for the same users, that brings the entry back to draft and
  then cancels it in a single step.
