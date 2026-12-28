import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as Order from "@point_of_sale/../tests/generic_helpers/order_widget_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as FeedbackScreen from "@point_of_sale/../tests/pos/tours/utils/feedback_screen_util";
import * as TicketScreen from "@point_of_sale/../tests/pos/tours/utils/ticket_screen_util";
import {inLeftSide} from "@point_of_sale/../tests/pos/tours/utils/common";
import {registry} from "@web/core/registry";
import {scan_barcode} from "@point_of_sale/../tests/generic_helpers/utils";

// "Bottled Water" adds "Bottle Deposit" with extra_qty = 2: the deposit line
// follows the water quantity, and stays a single line.
registry.category("web_tour.tours").add("DeltatechExtraLinePosTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottled Water", "1"),
            ProductScreen.orderLineHas("Bottle Deposit", "2"),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottled Water", "2"),
            ProductScreen.orderLineHas("Bottle Deposit", "4"),
            ProductScreen.checkOrderlinesNumber(2),
            // POSEXTRA-003: the deposit line was removed by hand; the next
            // water merges into the existing line (3 bottles), so the new
            // deposit line is for 3 bottles, not for the 1 just requested.
            ProductScreen.clickOrderline("Bottle Deposit", "4"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.selectedOrderlineHas("Bottle Deposit", "0"),
            ProductScreen.clickNumpad("⌫"),
            Order.doesNotHaveLine({productName: "Bottle Deposit"}),
            ProductScreen.checkOrderlinesNumber(1),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottled Water", "3"),
            ProductScreen.orderLineHas("Bottle Deposit", "6"),
            ProductScreen.checkOrderlinesNumber(2),
            // POSEXTRA-002: removing the main line removes its deposit too
            // (the first backspace sets it to 0, the second deletes it).
            ProductScreen.selectedOrderlineHas("Bottled Water", "3"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.selectedOrderlineHas("Bottled Water", "0"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.orderIsEmpty(),
        ].flat(),
});

// POSEXTRA-001: cancelling the configurator of a product with an extra
// product adds neither the product nor its extra line.
registry.category("web_tour.tours").add("DeltatechExtraLinePosCancelTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Configurable Chair"),
            Dialog.cancel(),
            ProductScreen.orderIsEmpty(),
        ].flat(),
});

// POSEXTRA-003: in a return preset the water line is -1, so the first
// deposit line is -2, not +2 taken from the requested quantity.
registry.category("web_tour.tours").add("DeltatechExtraLinePosReturnTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottled Water", "-1"),
            ProductScreen.orderLineHas("Bottle Deposit", "-2"),
            ProductScreen.checkOrderlinesNumber(2),
        ].flat(),
});

// POSEXTRA-004: deposits typed in by the cashier (empty bottles brought back)
// are not the generated line: they keep their quantity when a drink changes.
registry.category("web_tour.tours").add("DeltatechExtraLinePosManualTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottle Deposit", "2"),
            ProductScreen.clickDisplayedProduct("Bottle Deposit"),
            // A new line, not merged: `checkOrderlinesNumber` does not wait for it.
            ProductScreen.selectedOrderlineHas("Bottle Deposit", "1"),
            ProductScreen.checkOrderlinesNumber(3),
            ProductScreen.clickNumpad("5", "+/-"),
            ProductScreen.selectedOrderlineHas("Bottle Deposit", "-5"),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottled Water", "2"),
            ProductScreen.orderLineHas("Bottle Deposit", "4"),
            ProductScreen.orderLineHas("Bottle Deposit", "-5"),
            ProductScreen.checkOrderlinesNumber(3),
            // Without drinks only the generated line goes.
            ProductScreen.clickOrderline("Bottle Deposit", "-5"),
            ProductScreen.clickOrderline("Bottled Water", "2"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.selectedOrderlineHas("Bottled Water", "0"),
            ProductScreen.clickNumpad("⌫"),
            Order.doesNotHaveLine({productName: "Bottled Water"}),
            ProductScreen.checkOrderlinesNumber(1),
            ProductScreen.orderLineHas("Bottle Deposit", "-5"),
            // The generated line does not merge into the manual one.
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.orderLineHas("Bottle Deposit", "2"),
            ProductScreen.orderLineHas("Bottle Deposit", "-5"),
            ProductScreen.checkOrderlinesNumber(3),
        ].flat(),
});

// The deposit is returned with its product: partially, in a second return of
// the same receipt, and for two products sharing the same deposit.
registry.category("web_tour.tours").add("DeltatechExtraLinePosRefundTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Bottled Water"),
            ProductScreen.selectedOrderlineHas("Bottled Water", "1"),
            ProductScreen.clickNumpad("3"),
            ProductScreen.orderLineHas("Bottle Deposit", "6"),
            ProductScreen.clickDisplayedProduct("Canned Juice"),
            ProductScreen.orderLineHas("Bottle Deposit", "7"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Bank"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.clickNextOrder(),
            // First return: one water.
            ...ProductScreen.clickRefund(),
            TicketScreen.selectOrder("001"),
            // The first line of the receipt is selected already.
            ProductScreen.clickNumpad("1"),
            TicketScreen.toRefundTextContains("1", "Bottled Water"),
            TicketScreen.toRefundTextContains("2", "Bottle Deposit"),
            TicketScreen.confirmRefund(),
            PaymentScreen.isShown(),
            PaymentScreen.clickBack(),
            ProductScreen.orderLineHas("Bottled Water", "-1"),
            ProductScreen.orderLineHas("Bottle Deposit", "-2"),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Bank"),
            PaymentScreen.clickValidate(),
            FeedbackScreen.clickNextOrder(),
            // Second return of the same receipt: the other waters and the juice.
            ...ProductScreen.clickRefund(),
            TicketScreen.selectOrder("001"),
            // The first line of the receipt is selected already.
            ProductScreen.clickNumpad("2"),
            TicketScreen.toRefundTextContains("4", "Bottle Deposit"),
            inLeftSide(Order.hasLine({productName: "Canned Juice", run: "click"})),
            ProductScreen.clickNumpad("1"),
            TicketScreen.toRefundTextContains("5", "Bottle Deposit"),
            TicketScreen.confirmRefund(),
            PaymentScreen.isShown(),
            PaymentScreen.clickBack(),
            ProductScreen.orderLineHas("Bottle Deposit", "-5"),
            // Taking a product out of the return takes its deposit out too.
            ProductScreen.clickOrderline("Canned Juice", "-1"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "0"),
            ProductScreen.clickNumpad("⌫"),
            // Wait for the removal: `checkOrderlinesNumber` does not.
            Order.doesNotHaveLine({productName: "Canned Juice"}),
            ProductScreen.orderLineHas("Bottle Deposit", "-4"),
            ProductScreen.checkOrderlinesNumber(2),
        ].flat(),
});

// #4891: the generated line is added last, but the product line stays selected,
// so the quantity typed next is the one of the product. "Canned Juice" takes one
// deposit for each piece.
registry.category("web_tour.tours").add("DeltatechExtraLinePosSelectionTour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            // First addition: the deposit line is created.
            ProductScreen.clickDisplayedProduct("Canned Juice"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "1"),
            ProductScreen.clickNumpad("3"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "3"),
            ProductScreen.orderLineHas("Bottle Deposit", "3"),
            // Merged into the existing line: the old "3" is not continued.
            ProductScreen.clickDisplayedProduct("Canned Juice"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "4"),
            ProductScreen.clickNumpad("5"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "5"),
            ProductScreen.orderLineHas("Bottle Deposit", "5"),
            // Merged, after the deposit line was removed by hand: it is created again.
            ProductScreen.clickOrderline("Bottle Deposit", "5"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.selectedOrderlineHas("Bottle Deposit", "0"),
            ProductScreen.clickNumpad("⌫"),
            Order.doesNotHaveLine({productName: "Bottle Deposit"}),
            ProductScreen.clickDisplayedProduct("Canned Juice"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "6"),
            ProductScreen.clickNumpad("2"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "2"),
            ProductScreen.orderLineHas("Bottle Deposit", "2"),
            ProductScreen.checkOrderlinesNumber(2),
            // Barcode scan of a product that brings a new extra line.
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "0"),
            ProductScreen.clickNumpad("⌫"),
            ProductScreen.orderIsEmpty(),
            scan_barcode("4891000000017"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "1"),
            ProductScreen.clickNumpad("3"),
            ProductScreen.selectedOrderlineHas("Canned Juice", "3"),
            ProductScreen.orderLineHas("Bottle Deposit", "3"),
        ].flat(),
});
