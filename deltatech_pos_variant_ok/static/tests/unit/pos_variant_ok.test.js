import {describe, expect, test} from "@odoo/hoot";
import {ProductScreen} from "@point_of_sale/app/screens/product_screen/product_screen";
import {definePosModels} from "@point_of_sale/../tests/unit/data/generate_model_definitions";
import {mountWithCleanup} from "@web/../tests/web_test_helpers";
import {setupPosEnv} from "@point_of_sale/../tests/unit/utils";

definePosModels();

async function scan(values) {
    const store = await setupPosEnv();
    store.addNewOrder();
    const variant = store.models["product.product"].find((p) => p.product_template_attribute_value_ids.length);
    Object.assign(variant, {barcode: "VARIANT-1", ...values});
    const screen = await mountWithCleanup(ProductScreen, {props: {orderUuid: store.getOrder().uuid}});
    const found = await screen._getProductByBarcode({base_code: "VARIANT-1", code: "VARIANT-1"});
    return {found, variant};
}

describe("deltatech_pos_variant_ok", () => {
    test("an available variant is found by its barcode", async () => {
        const {found, variant} = await scan({variant_sale_ok: true, variant_pos_ok: true});
        expect(found?.id).toBe(variant.id);
    });

    test("a variant retired from the POS is not found", async () => {
        const {found} = await scan({variant_sale_ok: true, variant_pos_ok: false});
        expect(found).toBe(undefined);
    });

    test("a variant retired from sales is not found", async () => {
        const {found} = await scan({variant_sale_ok: false, variant_pos_ok: true});
        expect(found).toBe(undefined);
    });
});
