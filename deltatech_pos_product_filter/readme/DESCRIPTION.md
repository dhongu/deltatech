Shop staff often need to find the point of sale orders that contain a given item. Odoo 19 already
offers a *Product* option in the search of POS orders, but lists it at the end, after the point of
sale. This module moves that option right after the customer, where staff look for it first.

- **Product option next to Customer**: Typing in the search box of the POS orders offers the
  *Product* option right after the customer option. There is still a single *Product* option.
- **Search on order lines**: The option lists the orders that have at least one line whose product
  matches the typed text. The match is partial and ignores upper and lower case.
- **Search view only**: The module changes nothing but the position of this option in the search
  view. It has no Python code, no new fields, no menus and no access groups.

The module depends on *Point of Sale* (`point_of_sale`) and extends its standard POS order search
view, so it applies wherever that view is used. It does not add a product column to the list or to
any report, and it has no settings.

**About the "In-App Purchases" label on the Odoo Apps Store.** This module does not use any IAP service and does not consume credits. On Odoo 19 the label comes from the standard Point of Sale module, which depends on `partner_autocomplete` (Odoo's partner autocomplete service).
