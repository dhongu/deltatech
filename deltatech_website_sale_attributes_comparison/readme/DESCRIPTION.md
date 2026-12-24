Bridge between *eCommerce Attribute Values* (`deltatech_website_sale_attributes`) and the standard
product comparison (`website_sale_comparison`), installed automatically together with them. On a database where both were
already installed, update the apps list and install it from *Apps*.

**Specifications table.** The attribute values set to *Hidden* are left out of the *Specifications*
table of the product page (section or accordion). An attribute whose values on the product are all
hidden gets no row, and an attribute category left without attributes gets no header.

**Product comparison.** On the comparison page the hidden values are left out of every product's
column, both for the variant's own values and for the values of *Never* (no variant) attributes. An
attribute with no visible value for any of the compared products is dropped.

There is nothing to configure: the module uses the *Visibility* field of the attribute values.
