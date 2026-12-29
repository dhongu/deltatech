Customers often ask suppliers for a declaration that delivered goods meet their technical standards. This module stores each product's quality references and prints a numbered Declaration of Conformity for lots, invoices and deliveries.

- **Quality references**: A *Quality Control* tab on the product holds *Standard of Company*, *Data Sheet*, *Technical Specification* and *Standards*, printed when filled in.
- **Declaration records**: A *Declaration of Conformity* list (Sales product catalog menu) shows *Number*, *Date of Declaration*, *Product* and *Lot*. Printing numbers them from the `DC/` sequence; by hand, you type the number.
- **Print and create**: The print action on a lot, a posted customer invoice or a delivery to a customer creates the missing declarations in the company of that document and prints them: one per lot, or per product and date without a lot. Services are skipped. Receipts, returns, internal transfers, vendor bills and credit notes get no declaration.
- **Production date**: The lot gets a *Production Date* field. It dates the lot's declaration and, for lots with an expiration date, prints as the quality plan date. When it is empty, the declaration takes today's date.
- **Form code**: The code of the form in your quality management system is set on the company and printed at the end of the declaration. When it is empty, nothing is printed.
- **Second delivery form**: *Declaration of Conformity 2* on a delivery prints one declaration for all its lines, with product, quantity, lot, expiration date and storage conditions, and creates no records.

The module depends on Sales, `product_expiry` and `stock_account`. Internal users can edit declarations of their companies. The wording is fixed in the templates.
