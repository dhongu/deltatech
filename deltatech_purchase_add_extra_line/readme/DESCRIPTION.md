Purchase Add Extra Line Extension
=================================

This module introduces an automated process for adding extra lines (e.g., service fees, handling charges, or supplementary products) to Purchase Orders in Odoo. It's designed to help procurement teams consistently apply additional costs or items based on the primary products being purchased.

Key Features
============

1.  **Configurable Extra Products**:
    *   Allows users to define an **Extra Product** directly on the product template.
    *   Enables automated adding of this extra line whenever the primary product is added to a Purchase Order.

2.  **Flexible Pricing Logic**:
    *   The unit price for the extra line can be computed as a **percentage** of the primary product's price.
    *   If the percentage is set to zero, the standard price computation applies, so the extra line gets the vendor price of its own product, in the currency and unit of measure of the order.
    *   A unit price typed in on the extra line is kept and no longer recomputed from the main line. The quantity keeps following the main line. To go back to the computed price, delete the extra line — it is regenerated automatically.

3.  **Quantity in the Unit of the Product**:
    *   The quantity of the extra line is the quantity of the main line converted into the unit of measure of its product (20 boxes of 12 give 240 extra units), multiplied by the configured multiplier.

4.  **Received and Billed with the Main Line**:
    *   A service extra line (a deposit, a fee, a stamp) has no receipt of its own: it is received and billed together with its main line, whatever its own control policy. A partial receipt bills only the extra quantity of the received products.

5.  **Procurement Efficiency**:
    *   Reduces manual entry errors and ensures that all mandatory supplementary costs or items are included in every relevant Purchase Order.

Usage
=====

1.  Go to **Purchase > Products > Products**.
2.  Open a product and locate the **Extra Line Configuration** (typically in the Purchase or a dedicated tab).
3.  Select the **Extra Product** you want to associate and set the **Percentage** (if applicable).
4.  Create a new **Purchase Order** and add the primary product to the order lines.
5.  The system will automatically add the extra product as a separate line with the pre-calculated price.
