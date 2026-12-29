import {ProductScreen} from "@point_of_sale/app/screens/product_screen/product_screen";
import {patch} from "@web/core/utils/patch";

patch(ProductScreen.prototype, {
    async _getProductByBarcode() {
        const product = await super._getProductByBarcode(...arguments);
        // Products without attributes follow the checkbox of the template, as in standard Odoo
        const isVariant = product?.product_template_attribute_value_ids?.length;
        if (isVariant && (product.variant_sale_ok === false || product.variant_pos_ok === false)) {
            return undefined;
        }
        return product;
    },
});
