Restricts who can see the data of the **Sales Analysis** (Sales \> Reporting) and
**Invoice Analysis** (Accounting/Invoicing \> Reporting) reports,
independently of any other access a user already has (Salesperson,
Invoicing, Accounting...).

Two new groups control visibility:

- **Rapoarte Vânzări/Facturi: doar propriile înregistrări** - sees only
  his own records (Salesperson on the order / invoice).
- **Rapoarte Vânzări/Facturi: toate înregistrările** - sees every
  record.

A user assigned to neither group does not see the menus of these two
reports. If the user still reaches them (a dashboard, an export, a direct
link), the reports are empty, with no access error. Nobody is granted either group automatically - assignment
is manual, from Settings \> Users.
