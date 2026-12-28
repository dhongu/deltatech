/** @odoo-module **/

import {PosOrderline} from "@point_of_sale/app/models/pos_order_line";
import {patch} from "@web/core/utils/patch";

patch(PosOrderline.prototype, {
    setFullProductName() {
        super.setFullProductName(...arguments);
        this.full_product_name = this._addReference(this.full_product_name);
    },

    get orderDisplayProductName() {
        const result = super.orderDisplayProductName;
        return {...result, name: this._addReference(result.name)};
    },

    _addReference(name) {
        const reference = this.config?.line_show_reference && this.product_id?.default_code;
        return reference ? `[${reference}] ${name}` : name;
    },
});
