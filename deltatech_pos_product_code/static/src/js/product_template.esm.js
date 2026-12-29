/** @odoo-module **/

import {ProductTemplate} from "@point_of_sale/app/models/product_template";
import {normalize} from "@web/core/l10n/utils";
import {patch} from "@web/core/utils/patch";

patch(ProductTemplate.prototype, {
    /**
     * The search also finds the barcodes of the packagings and the product codes of the vendors.
     */
    get searchString() {
        const standard = super.searchString;
        return this.cacheValues("searchStringWithCodes", () => {
            const codes = this.product_variant_ids.flatMap((variant) =>
                variant.backLink("<-product.uom.product_id").map((packaging) => packaging.barcode)
            );
            codes.push(this.pos_supplier_codes);
            return [standard, ...codes.filter(Boolean).map((code) => normalize(code))].join(" ");
        });
    },
});
