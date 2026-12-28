Product Codification
=====================

This module enhances Odoo's product management by providing advanced tools for automated internal reference generation, barcode management, and data consistency.
It is designed for businesses that require strict and structured product codification across their entire catalog.

Key Features
------------

- Automated internal reference generation based on predefined sequences.
- Improved barcode management for product identification.
- GTIN-13 allocation from the GS1 company prefix: each new product receives the next free code in the range assigned by GS1, with the check digit computed automatically.
- Consistency checks to prevent duplicate product codes.
- Supports both products and product variants.
- Variant references built from attribute values: reference root on the product, short code on each attribute value, separator per company (e.g. `TS100-RED-XL`).
- Preview before existing references are recalculated; references typed by hand are kept unless ticked.

Usage
-----

- Navigate to Inventory > Products > Products.
- Create a new product or edit an existing one.
- The system will assist in generating or validating the product reference (Internal Reference) according to company rules.

