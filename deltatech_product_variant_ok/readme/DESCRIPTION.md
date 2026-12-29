Odoo has the *Sales* and *Purchase* checkboxes only on the product template: they apply to all sizes and colours
or to none. To stop selling one variant you must archive it or exclude the combination, and both also block it on
purchases and in the shop.

This module adds two checkboxes on each variant, ticked by default:

- **Variant Can Be Sold**
- **Variant Can Be Purchased**

A retired variant stays active: its stock, prices, reports and existing documents are kept.

The checkboxes stay in step with those of the template: when the last variant is unticked the template is unticked
too, and ticking the template again ticks all its variants.

The module only holds the checkboxes. The effect comes from the bridge modules, which install themselves together with
the applications: `deltatech_sale_variant_ok`, `deltatech_purchase_variant_ok`, `deltatech_website_sale_variant_ok`
and `deltatech_pos_variant_ok`.
