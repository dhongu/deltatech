Adds the **Variant Available in POS** checkbox on the product variant, in step with the *Point of Sale* checkbox of the
template.

In the Point of Sale, a variant retired from the POS or from sales:

- is shown as not available in the variant selector and cannot be added to the order;
- is not found when its barcode is scanned.

The variant remains loaded in the session, so refunds and existing orders keep working.

The module installs itself when both the *Point of Sale* application and `deltatech_product_variant_ok` are installed.
