Extends sale quantity multiples to eCommerce. Product minimum and multiple
quantities are enforced on all sales orders, backend and website, and the active
restrictions are displayed on product and cart pages.

**Website Check Quantity** (unticked by default) limits the rules of a product to
website orders: quotations entered in the backend then keep the typed quantity.

Cart quantities are normalized before Odoo checks stock. If stock availability
caps a request, the cart falls back to the greatest available quantity that still
satisfies both rules. Variant changes refresh the displayed restrictions.
