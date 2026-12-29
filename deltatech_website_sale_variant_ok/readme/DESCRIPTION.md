Applies the *Variant Can Be Sold* checkbox of `deltatech_product_variant_ok` to the online shop:

- the retired combination is greyed out on the product page, which opens on the first variant that can be sold;
- the cart refuses the variant on the server, also when the request does not come from the page;
- a variant retired after it was added to a cart can be reduced or removed, but not increased;
- a product without any variant for sale disappears from the shop.

The module installs itself when both the *eCommerce* application and `deltatech_product_variant_ok` are installed.
