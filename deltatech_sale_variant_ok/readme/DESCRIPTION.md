Applies the *Variant Can Be Sold* checkbox of `deltatech_product_variant_ok` to quotations and sales orders:

- the retired variants are missing from the product field of the line and from the product catalog;
- the product configurator and the order grid show the combination as not available;
- a new line with a retired variant is refused by the server, also when it comes from an import or from the API.

With the *Rental* application, a product that is only rented (*Rental* ticked, *Sales* unticked) can still be added to
rental orders.

Existing orders are not changed: they can still be edited and confirmed.

The module installs itself when both the *Sales* application and `deltatech_product_variant_ok` are installed.
