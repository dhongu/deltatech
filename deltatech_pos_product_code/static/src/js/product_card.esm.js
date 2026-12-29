/** @odoo-module **/

import {ProductCard} from "@point_of_sale/app/components/product_card/product_card";
import {patch} from "@web/core/utils/patch";
import {usePos} from "@point_of_sale/app/hooks/pos_hook";

patch(ProductCard.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
    },

    // A product with several variants has no code of its own: each variant has one.
    get productCode() {
        const {default_code: reference, barcode} = this.props.product || {};
        switch (this.pos.config.product_card_code) {
            case "reference":
                return reference || "";
            case "barcode":
                return barcode || "";
            case "reference_barcode":
                return reference || barcode || "";
        }
        return "";
    },
});
