Keeps the product categories of each company apart in a multi-company
database.

Features:

- **Company** field on the product category form (visible to the users
  with access to several companies). A new category gets the current
  company; an empty company makes the category shared by all companies.
- Setting **Share product category to all companies** (Settings > General
  Settings > Companies, in debug mode). Ticked (the default), every
  company sees all the categories. Unticked, it activates the
  multi-company record rule: each company sees only its own categories
  and the shared ones.
- Saving the settings puts the standard categories ("All", "Goods",
  "Expenses", "Services") back without a company, so they stay shared.
- A new product gets the current company by default; clear its
  **Company** field to share it with all companies.

On installation, the existing categories stay without a company, so they
stay shared by all companies. Set the company on the categories that belong
to only one company before unticking the setting.
