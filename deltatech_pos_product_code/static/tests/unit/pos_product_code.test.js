import {describe, expect, test} from "@odoo/hoot";
import {ProductScreen} from "@point_of_sale/app/screens/product_screen/product_screen";
import {definePosModels} from "@point_of_sale/../tests/unit/data/generate_model_definitions";
import {mountWithCleanup} from "@web/../tests/web_test_helpers";
import {setupPosEnv} from "@point_of_sale/../tests/unit/utils";

definePosModels();

async function setupProduct(config = {}) {
    const store = await setupPosEnv();
    Object.assign(store.config, config);
    const product = store.models["product.template"].get(5);
    const variant = product.product_variant_ids[0];
    Object.assign(product, {default_code: "REF-5", barcode: "5940000000005"});
    Object.assign(variant, {default_code: "REF-5", barcode: "5940000000005"});
    return {store, product, variant};
}

const find = (store, word) =>
    store.getProductsBySearchWord(word, store.models["product.template"].getAll()).map((product) => product.id);

describe("deltatech_pos_product_code", () => {
    test("the search finds the packaging barcode and the vendor code", async () => {
        const {store, product, variant} = await setupProduct();
        expect(find(store, "BOX-12")).toEqual([]);
        expect(find(store, "vnd-ăâ")).toEqual([]);

        store.models["product.uom"].create({
            id: 901,
            barcode: "BOX-12",
            product_id: variant,
            uom_id: store.models["uom.uom"].getFirst(),
        });
        product.pos_supplier_codes = "VND-ĂÂ OTHER-7";
        product.onUpdate();

        expect(find(store, "box-12")).toEqual([product.id]);
        expect(find(store, "vnd-ăâ")).toEqual([product.id]);
        expect(find(store, "other-7")).toEqual([product.id]);
        // The standard search still works
        expect(find(store, "ref-5")).toEqual([product.id]);
    });

    test("the search on the server also asks for the packaging and the vendor", async () => {
        const {store} = await setupProduct();
        store.addNewOrder();
        const screen = await mountWithCleanup(ProductScreen, {props: {orderUuid: store.getOrder().uuid}});
        expect(screen.loadProductFromDBDomain("X1").slice(0, 4)).toEqual([
            "|",
            "|",
            ["product_variant_ids.product_uom_ids.barcode", "ilike", "X1"],
            ["seller_ids.product_code", "ilike", "X1"],
        ]);
    });

    test("the reference is written before the name only with the option", async () => {
        const {store, product} = await setupProduct({line_show_reference: false});
        store.addNewOrder();
        const plain = await store.addLineToCurrentOrder({product_tmpl_id: product});
        expect(plain.getFullProductName()).toBe(product.name);
        expect(plain.orderDisplayProductName.name).toBe(product.name);

        store.config.line_show_reference = true;
        store.addNewOrder();
        const line = await store.addLineToCurrentOrder({product_tmpl_id: product});
        expect(line.getFullProductName()).toBe(`[REF-5] ${product.name}`);
        expect(line.orderDisplayProductName.name).toBe(`[REF-5] ${product.name}`);

        line.product_id.default_code = false;
        line.setFullProductName();
        expect(line.getFullProductName()).toBe(product.name);
    });

    for (const [option, code] of [
        ["none", null],
        ["reference", "REF-5"],
        ["barcode", "5940000000005"],
        ["reference_barcode", "REF-5"],
    ]) {
        test(`the card with the option ${option}`, async () => {
            const {store, product} = await setupProduct({product_card_code: option});
            store.addNewOrder();
            await mountWithCleanup(ProductScreen, {props: {orderUuid: store.getOrder().uuid}});
            const selector = `article[data-product-id="${product.id}"] .product-code`;
            expect(selector).toHaveCount(code ? 1 : 0);
            if (code) {
                expect(selector).toHaveText(code);
            }
        });
    }

    test("without a reference the card shows the barcode", async () => {
        const {store, product} = await setupProduct({product_card_code: "reference_barcode"});
        product.default_code = false;
        store.addNewOrder();
        await mountWithCleanup(ProductScreen, {props: {orderUuid: store.getOrder().uuid}});
        expect(`article[data-product-id="${product.id}"] .product-code`).toHaveText("5940000000005");
    });
});
