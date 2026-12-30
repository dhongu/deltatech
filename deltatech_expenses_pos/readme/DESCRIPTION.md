A taxi receipt or a small advance is often paid from the drawer of the shop. With the standard *Cash Out*, the
accountant then has to find out what the money was for.

With this module, the cashier chooses **Expense from Drawer** in the POS menu and fills in what was paid. The cash
move belongs to the POS session, so the closing counts it, and it is posted on the right account from the start.

- **Expense**: the cashier chooses a category and attaches a photo or a PDF of the receipt. Services paid directly
  from the cash register (accounts 612, 613, 622-626, 628) are posted at once.
- **Expense through an expense report**: for the other accounts, such as materials, and for receipts with the VAT
  code of the company. The money goes on 542 and the expense report, already filled in, waits for the accountant.
- **Advance** (542) to an employee: the expense report is created in the *Advance* status, without a second entry.
- **Rules**: a limit for each payment, the categories allowed in each POS, only the user of the session or a POS
  manager, no advance to themselves. The rule of `deltatech_expenses` for a new advance over an unjustified one
  applies here too.
- It uses the standard cash out, so the modules that send the cash moves to the fiscal printer keep working.
