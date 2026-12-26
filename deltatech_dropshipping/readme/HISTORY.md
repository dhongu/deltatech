## 19.0.1.1.7 (2026-12-26)

- Romanian translation added for the purchase price warning on the purchase order; consultant sheet updated.

## 19.0.1.1.6 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.1.5 (2026-12-08)

- Contact address is now support@terrabit.ro in the manifest (`support`). No code change.

## 19.0.1.1.4 (2026-11-24)

- Loss warning on drop-shipping purchase orders: purchase and sale prices are now compared after
  line discounts, on the product's base unit of measure and in the company currency (at each
  order's date), so a different currency or unit no longer raises a false warning and a
  discounted sale below cost is no longer missed (#3384).

## 19.0.1.1.3 (2026-10-22)

- Listed on Odoo Apps as *Drop Shipping Enhanced* (was *Drop Shipping*). The technical name `deltatech_dropshipping` does not change.

## 19.0.1.1.2 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.1.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
