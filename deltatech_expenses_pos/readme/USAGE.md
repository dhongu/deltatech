1. In the POS menu (the button on the top right), choose **Expense from Drawer**.

   ![POS menu](static/description/en/03_meniu_pos.png)

2. For an expense, fill in the amount, the category and the description, and attach the receipt. Check **The receipt
   has the VAT code of our company** when it does. The employee is asked only when an expense report is needed.

   ![Expense paid on a receipt](static/description/en/04_plata_bon.png)

3. For an advance, choose **Advance**, the employee and the amount.

   ![Advance to an employee](static/description/en/05_avans_angajat.png)

4. The accountant opens the expense report, checks the supplier, the date and the VAT of the receipt, and validates
   it. For an advance, the receipts are added first.

   ![Expense report created from the POS](static/description/en/06_decont.png)

**Good to know**

- The limit is internal. The module does not add up the payments of a day and does not check the legal cash limits.
- A cash move deleted in the POS cancels its expense report. If the report is validated, it must be invalidated first.
- An invalidated expense report keeps its cash move. It can be approved again only with the same amount, date and
  employee.
- The rest of an advance is not returned in the drawer of the POS: it goes to the journal of the differences.
- When the cash journal records the advances itself (*Advance and Settlement via Bank Statement / Cash Register*),
  an advance does not create an expense report.
- The slip printed by the POS is not the payment order (form 14-4-4).
