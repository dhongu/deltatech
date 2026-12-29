/** @odoo-module **/

import {PosStore} from "@point_of_sale/app/services/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    // The standard domain starts with its alternatives, joined by "|": two more go in front.
    searchProductsFromDBDomain(searchProductWord) {
        return [
            "|",
            "|",
            ["product_variant_ids.product_uom_ids.barcode", "ilike", searchProductWord],
            ["seller_ids.product_code", "ilike", searchProductWord],
            ...super.searchProductsFromDBDomain(...arguments),
        ];
    },
});
