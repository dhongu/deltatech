## 19.0.1.1.0 (2026-12-08)

- Products without vendor bills in the last 12 months are reset instead of keeping the old values.
- The unit price is converted to the unit of measure of the product.
- Lines with a zero or negative amount (free items, discount lines) are no longer taken into account.
- The values are per company (company dependent fields, in the company currency).
- The fields are read-only and use the Product Price precision.
- Tests for the excluded bills, the unit of measure conversion, the reset and multi-company.

## 19.0.1.0.2 (2026-12-04)

- Description rewritten after the code: simple average, vendor credit notes excluded, values per product.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.1 (2026-10-23)

- New module icon and main image for the Odoo Apps Store (banner).

## 19.0.1.0.0 (2026-10-17)

- Migration to 19.0.
- The raw query that fills the minimum, maximum and average purchase prices
  is built with `SQL()`, and the cached values of the product templates are
  invalidated after the update, so the form shows the new prices right away.
- The test now checks the computed prices (10, 20 and 15 for two vendor bills
  of 10 and 20).
