1. Prepare a journal whose default account is **542** (advances to be settled). Choose it as the
   **Expense Journal** of each report.
2. The **Cash Journal** (the first cash journal by default), the **Diem Journal** (a general
   journal) and the **Diem Account** (625 by default) are filled in on the report and can be
   changed there.
3. In *Settings > Users*, give each user a role for expense reports: **Angajat** (employee),
   **Aprobator** (approver) or **Contabil** (accountant).
4. On each employee, the **Work Contact** is used as partner on the journal entries; without it,
   the entries are posted without a partner.
5. For expense reports in a foreign currency, create a cash journal with that **Currency** (account
   5314) and an expense journal on a 542 account in foreign currency, keep the exchange rates up to
   date and set the exchange gain/loss accounts (765/665) in *Accounting > Settings*.
6. For bank transfers to the personal card of the employee and for company cards, set an
   **Outstanding Payments** and an **Outstanding Receipts** account (5125 "Sume în curs de
   decontare") on the payment methods of the bank / card journal. The company card journal can be
   set on the employee (*Settings* tab, **Company Card Journal**).
7. In *Accounting > Configuration > Settings*, section **Expenses Deduction**, choose what happens when an
   advance is given to an employee who did not justify the previous one (warning, the default, or blocking)
   and who receives the activities for the overdue advances. The public holidays are the ones of the
   company working schedule (*Public Holidays*, or the global time off of the schedule).
