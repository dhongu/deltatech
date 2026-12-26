## 20.0.0.0.5 (2026-12-26)

- **Fix: the Cost of Goods column and its total were missing from the quotation and order lists.** The menus of Odoo 20 open other list views than the ones the module extended. The column is now added to the base list, so all the lists have it, for the users in the "Can See Cost Of Goods" group.

## 20.0.0.0.4 (2026-10-26)

- The cost of goods is converted from the product unit of measure to the line unit, from the cost currency to the order currency, and is read in the order company.
- The Cost of Goods field is restricted to the "Can See Cost Of Goods" group, so other users can no longer read it through export or RPC.
- Cost of Goods is no longer copied when an order is duplicated, so users outside the "Can See Cost Of Goods" group can duplicate orders without an access error.

## 19.0.0.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
