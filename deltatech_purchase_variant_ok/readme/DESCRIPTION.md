Applies the *Variant Can Be Purchased* checkbox of `deltatech_product_variant_ok` to purchase orders:

- the retired variants are missing from the product field of the line and from the product catalog;
- the purchase grid shows the combination as not available;
- a request for quotation with a retired variant cannot be confirmed, and the message names the variants.

The requests created by the replenishment rules are still created, but they remain drafts until the variant is removed.

The module installs itself when both the *Purchase* application and `deltatech_product_variant_ok` are installed.
