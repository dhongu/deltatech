This module extends the Point of Sale functionality to display the stock quantity and the price directly on the product cards.

Key features:

- Shows the stock quantity of the register's warehouse for each product, updated live.
- Shows product price on the same badge.
- Stock and price information is displayed as a badge on the product image.
- Toggle stock and price visibility through POS settings.
- Choose, per register, whether the badge shows the stock on hand or the available quantity
  (stock minus everything already reserved for other operations: deliveries, internal
  transfers, manufacturing).
- Products with nothing left show the quantity in red; adding one to the order raises a
  warning but does not block the sale.
- Optionally, per register: refuse the payment when the stock is not enough. The server checks
  the stock when the payment is opened and again when it is validated, and the register lists
  the products, the quantity on the order and the quantity left. Off by default.
- Compatible with the Odoo 19 OWL architecture.
- Only displays stock for storable products.

**About the "In-App Purchases" label on the Odoo Apps Store.** This module does not use any IAP service and does not consume credits. On Odoo 19 the label comes from the standard Point of Sale module, which depends on `partner_autocomplete` (Odoo's partner autocomplete service).
