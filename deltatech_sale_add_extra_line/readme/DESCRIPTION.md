# Sale Add Extra Line Module

The **deltatech_sale_add_extra_line** module is an Odoo addon that provides automated functionality for adding extra product lines to sale orders based on the products being sold.

## Features

- **Automatic Extra Line Addition**: Automatically adds an extra line for configured products in sale orders
- **Product Configuration**: The product added in the extra line can be configured in the product template
- **Smart Price Calculation**: The unit price of the extra line is computed from the percent configured in the product. If the percent is zero, the standard price computation applies, so the extra line gets the price of its own product in the pricelist, currency and unit of measure of the order
- **Manual Price Override**: A unit price typed in on the extra line is kept and no longer recomputed from the main line. The quantity keeps following the main line. To go back to the computed price, delete the extra line — it is regenerated automatically
- **Quantity-based Calculation**: The quantity of the extra product is calculated based on the quantity of the main product, converted into the unit of measure of the product (20 boxes of 12 give 240 extra units), and a configurable multiplier
- **Delivered and Invoiced with the Main Line**: A service extra line (a deposit, a fee, a stamp) has no delivery of its own: it is delivered and invoiced together with its main line, whatever its own invoicing policy. A partial delivery invoices only the extra quantity of the delivered products, and a return takes it back on the credit note
- **Product Catalog Support**: A product added, updated or removed from the product catalog of the order keeps its extra line in step
- **Confirmed Orders Keep Their Terms**: A confirmed order keeps the extra product and the multiplier it was confirmed with, even if the product settings change later; only new lines use the current settings
- **eCommerce Cart Support**: Orders placed from the online shop get the extra line as well — it is created when the main product is added to the cart, follows every quantity change and is removed together with the main line
- **Protected Extra Line (for developers)**: A module can mark an extra line as protected through the `_is_protected_extra_line` hook, for a fixed amount such as a packaging deposit. The line then takes the price of its product, without price list or discounts, does not count for the free shipping threshold, and has no buttons in the eCommerce cart. No line is protected by default
- **Point of Sale**: The separate module `deltatech_sale_add_extra_line_pos` adds the extra line in the Point of Sale too (quantity only, the percent is not applied)

## How It Works

1. **Product Configuration**: In the product template, you can configure:
   - An extra product that should be automatically added
   - A percentage for price calculation
   - A quantity multiplier for the extra product

2. **Automatic Addition**: When a product with extra product configuration is added to a sale order, the system automatically:
   - Adds the configured extra product as a new line
   - Calculates the appropriate quantity based on the main product quantity
   - Sets the price based on the configured percentage or list price

3. **Dynamic Updates**: When quantities of main products are modified, the extra product quantities are automatically recalculated and updated accordingly

## Use Cases

This module is particularly useful for:

- **Service Charges**: Automatically adding service fees based on product sales
- **Mandatory Accessories**: Adding required accessories or complementary products
- **Packaging Materials**: Adding packaging costs based on product quantities
- **Installation Services**: Adding installation or setup services for certain products
- **Warranty Extensions**: Automatically including warranty products

## Technical Implementation

The module extends the standard Odoo sale order functionality by:

- Adding fields to product templates for extra product configuration
- Synchronizing the extra line from the order form (onchange on the order lines), from the product catalog and from the eCommerce cart
- Implementing quantity and price calculation logic
- Following the delivered and invoiced quantities of the main line on a service extra line

This automation helps businesses ensure consistency in their sales processes and reduces manual errors when adding related products or services to customer orders.
