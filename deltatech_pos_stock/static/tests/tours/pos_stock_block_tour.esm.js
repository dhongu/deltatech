/** @odoo-module **/
/* global posmodel */

import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as OfflineUtil from "@point_of_sale/../tests/generic_helpers/offline_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import {PaymentInterface} from "@point_of_sale/app/utils/payment/payment_interface";
import {registry} from "@web/core/registry";
import {run} from "@point_of_sale/../tests/generic_helpers/utils";

const PRODUCT = "Blocked POS Product";

class FakeTerminal extends PaymentInterface {
    async sendPaymentRequest() {
        window.terminalRequests++;
        return true;
    }
}

const start = () => [Chrome.startPoS(), Dialog.confirm("Open Register")];

const setQuantity = (quantity) => [
    ProductScreen.clickNumpad(quantity),
    ProductScreen.selectedOrderlineHas(PRODUCT, quantity),
];

const shortageIs = (ordered, left) => [
    {
        content: `${ordered} on the order, ${left} left`,
        trigger:
            `.modal .pos-stock-shortage tr:has(.shortage-name:contains("${PRODUCT}"))` +
            `:has(.shortage-ordered:contains(/^\\s*${ordered}\\s/)):has(.shortage-left:contains(/^\\s*${left}\\s/))`,
    },
    {content: "close the list", trigger: ".modal .modal-footer .btn-primary", run: "click"},
    {content: "the list is closed", trigger: "body:not(:has(.modal))"},
];

// Another register or the warehouse takes the goods while this order is open
const setStock = (quantity) =>
    run(async () => {
        const product = posmodel.models["product.product"].getAll().find((p) => p.display_name === PRODUCT);
        const [quant] = await posmodel.data.call("stock.quant", "search_read", [
            [
                ["product_id", "=", product.id],
                ["location_id.usage", "=", "internal"],
            ],
            ["id"],
        ]);
        await posmodel.data.call("stock.quant", "write", [[quant.id], {quantity}]);
    }, `the stock is now ${quantity}`);

const warningIs = (text) => ({content: text, trigger: `.o_notification:contains("${text}")`});

registry.category("web_tour.tours").add("deltatech_pos_stock_block", {
    steps: () =>
        [
            start(),
            ProductScreen.clickDisplayedProduct(PRODUCT),
            setQuantity("4"),
            ProductScreen.clickPayButton(false),
            shortageIs(4, 3),
            // The order stays on the screen, ready to be corrected
            ProductScreen.isShown(),
            setQuantity("3"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Cash"),
            setStock(2),
            PaymentScreen.clickValidate(),
            shortageIs(3, 2),
            PaymentScreen.isShown(),
            setStock(3),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            Chrome.endTour(),
        ].flat(Infinity),
});

registry.category("web_tour.tours").add("deltatech_pos_stock_block_fast_payment", {
    steps: () =>
        [
            start(),
            ProductScreen.clickDisplayedProduct(PRODUCT),
            setQuantity("4"),
            ProductScreen.clickFastPaymentButton("Bank"),
            shortageIs(4, 3),
            run(() => {
                if (posmodel.getOrder().payment_ids.length) {
                    throw new Error("the refused payment is still on the order");
                }
            }, "no payment line is left on the refused order"),
            setQuantity("3"),
            ProductScreen.clickFastPaymentButton("Bank"),
            FeedbackScreen.isShown(),
            Chrome.endTour(),
        ].flat(Infinity),
});

registry.category("web_tour.tours").add("deltatech_pos_stock_block_terminal", {
    steps: () =>
        [
            start(),
            ProductScreen.clickDisplayedProduct(PRODUCT),
            setQuantity("3"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Bank"),
            run(() => {
                const line = posmodel.getOrder().payment_ids[0];
                window.terminalRequests = 0;
                line.payment_method_id.payment_interface = new FakeTerminal(posmodel, line.payment_method_id);
                line.setPaymentStatus("pending");
            }, "the bank payment goes through a terminal"),
            setStock(1),
            {content: "charge the card", trigger: ".paymentline_status_actions_button_send", run: "click"},
            shortageIs(3, 1),
            run(() => {
                if (window.terminalRequests) {
                    throw new Error("the card was charged for a refused order");
                }
            }, "the terminal was not called"),
            setStock(3),
            {content: "charge the card again", trigger: ".paymentline_status_actions_button_send", run: "click"},
            {content: "the card is charged", trigger: ".paymentline_status_title_paid"},
            // The money is taken: from now on the order cannot be refused any more
            setStock(0),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            Chrome.endTour(),
        ].flat(Infinity),
});

registry.category("web_tour.tours").add("deltatech_pos_stock_block_offline", {
    steps: () =>
        [
            start(),
            ProductScreen.clickDisplayedProduct(PRODUCT),
            setQuantity("4"),
            // Without the "Connection Lost" dialog of the register: it opens at the first failed
            // synchronisation, at an unpredictable moment, and covers the next button
            OfflineUtil.setOfflineMode(true),
            ProductScreen.clickPayButton(),
            warningIs("The stock could not be checked on the server"),
            PaymentScreen.clickPaymentMethod("Cash"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            // The order was saved locally: the cashier goes on with the next one
            FeedbackScreen.clickNextOrder(),
            ProductScreen.isShown(),
            // The paid order is synchronised as usual, although the stock does not cover it
            OfflineUtil.setOnlineMode(),
            run(async () => {
                // The register checks the connection by itself; the synchronisation is refused until then
                const {network, connectivity} = posmodel.data;
                for (let i = 0; i < 100 && (network.offline || connectivity.requestLostAt); i++) {
                    await new Promise((resolve) => setTimeout(resolve, 100));
                }
                await posmodel.syncAllOrders({throw: true});
            }, "the connection is back"),
            Chrome.endTour(),
        ].flat(Infinity),
});

registry.category("web_tour.tours").add("deltatech_pos_stock_block_off", {
    steps: () =>
        [
            start(),
            ProductScreen.clickDisplayedProduct(PRODUCT),
            setQuantity("4"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Cash"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.isShown(),
            Chrome.endTour(),
        ].flat(Infinity),
});
