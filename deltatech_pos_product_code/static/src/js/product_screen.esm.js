/** @odoo-module **/

import {ProductScreen} from "@point_of_sale/app/screens/product_screen/product_screen";
import {patch} from "@web/core/utils/patch";

patch(ProductScreen.prototype, {
    // The standard domain starts with its alternatives, joined by "|": two more go in front.
    loadProductFromDBDomain(searchProductWord) {
        return [
            "|",
            "|",
            ["product_variant_ids.product_uom_ids.barcode", "ilike", searchProductWord],
            ["seller_ids.product_code", "ilike", searchProductWord],
            ...super.loadProductFromDBDomain(...arguments),
        ];
    },
});
