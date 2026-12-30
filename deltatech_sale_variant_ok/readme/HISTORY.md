# 20.0.1.0.1 (2026-12-30)

- Fixed: searching in the *Product* column of a quotation failed with
  `Invalid field product.template.variant_sale_ok`. A product is now offered as
  long as at least one of its variants can be sold.
- Fixed: the product domain of the order lines was invalid when another module,
  such as *Rental* (`sale_renting`), defines it as an expression.

# 20.0.1.0.0 (2026-12-29)

- First version.
