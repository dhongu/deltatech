# 20.0.1.3.0 (2026-12-28)

- Variant references from attribute values: a reference root on the product, a reference code on each attribute value and a separator per company. The order of the codes follows the attribute sequence; attributes that do not create variants are ignored. Only new variants are filled in automatically.
- "Recalculate Variant References" shows the current and the new reference of each variant before anything is changed. References set by hand or by another source are not ticked. The old and new references are logged on the product.
- Duplicate references and values without code are shown on the product; such variants are left without reference.
- "Force new internal code" is refused on products with a reference root.
- Nothing changes on upgrade: the feature is active only on products with a reference root.

# 20.0.1.2.4 (2026-12-28)

- Fix: products created together in one batch (imports, several variants at once) with GS1 barcode generation now receive distinct GTINs. Before, they all got the same code and the whole batch was rejected as a duplicate barcode. Port of 19.0.1.2.4.

# 20.0.1.2.3 (2026-11-27)

- Fix: a code already used no longer moves the category sequence to the highest code found in the whole table. An old archived code or a hand-typed one far above the counter (e.g. CP3000023 next to CP08xxxx) made the sequence jump to 3000024. The sequence now skips only the codes that are taken; if more than 1000 consecutive codes are taken (large import), the counter moves past the highest code within the next 100000 numbers, and an error is raised if no free code is found.

# 20.0.1.2.2 (2026-11-12)

- Fix: an empty-string Internal Reference (from imports or API calls) is now treated like an empty one, so the code is generated from the category sequence instead of leaving the reference empty and giving a random barcode.
- Consultant sheet (`readme/FISA_CONSULTANT.md`), usage guide with screenshots and Romanian translation of the "Prefix Barcode" and "Products" labels on the category form.

# 20.0.1.2.1 (2026-10-14)

- The Python uniqueness check of the internal reference honours the "Allow duplicate product codes" group of `deltatech_product_unique_code` when that module is installed: users in the group can again save duplicate codes.

# 20.0.1.2.0 (2026-10-14)

- Internal reference uniqueness checked in Python on product templates and variants, instead of the SQL constraint `unique(default_code, active, company_id)`, which let duplicates through when the product is shared (no company: in PostgreSQL NULL != NULL) and between a shared product and a company product. Variants are now checked too: the internal reference is written there. One indexed query per batch, so imports stay fast; only active products conflict, also when the context comes with `active_test=False` (marketplace imports). Ported from 18.0.

# 20.0.1.1.1 (2026-10-09)

- Apps Store banner (banner.json).

# 20.0.1.1.0 (2026-10-07)

- Barcodes from the GS1 company prefix: on the product category, "Barcode Source" = "GS1 company prefix" allocates to each new product the next free GTIN-13 in the range of the prefix received from GS1 (prefix + item reference + check digit). Product and packaging barcodes, including archived ones, are taken into account; the category shows how many codes are still free, and an error is raised when the range is used up.
- The default internal barcode prefix of new categories is now 20 (GS1 range for internal use) instead of 40, which belongs to GS1 Germany. Existing categories keep their prefix.

# 20.0.1.0.7 (2026-10-02)

- Migration to Odoo 20.0.
- Fix: "Find Duplicate" on product variants pointed to a non-existent action
  (`product.product_open_variants`) and queried a `company_id` column that
  `product_product` does not have; it now opens the variants list
  (`product.product_variant_action`) and takes the company from the template.
  Pending changes are flushed before the duplicate search.

# 19.0.1.0.7

- Own module icon, instead of the generic gears it had.

# Changelog

## 19.0.1.0.6 (2026-09-25)

- Fix: the category sequence could propose an internal reference that was
  already used. Its counter does not know about codes created outside the
  sequence (catalog imports, supplier invoice imports, mass renumbering,
  manually typed codes), so "New internal code" and automatic coding on
  product creation failed with "Internal Reference already exists". When the
  proposed code is taken (including by archived products or other companies),
  the sequence is now moved past the highest number already used with its
  prefix/suffix and the next number is taken. Sequences with date ranges are
  not synchronised. Ported from the Agroamat project.
