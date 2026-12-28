/** @odoo-module **/

import OrderPaymentValidation from "@point_of_sale/app/utils/order_payment_validation";
import {PaymentScreen} from "@point_of_sale/app/screens/payment_screen/payment_screen";
import {PosStore} from "@point_of_sale/app/services/pos_store";
import {StockShortageDialog} from "./stock_shortage_dialog.esm";
import {_t} from "@web/core/l10n/translation";
import {patch} from "@web/core/utils/patch";

// After this long without an answer, the register sells as if it were offline.
export const STOCK_CHECK_TIMEOUT = 5000;

patch(PosStore.prototype, {
    /**
     * Ask the server whether the order can be sold from stock and list what is missing.
     *
     * Without an answer (no connection, slow network, server error) the sale goes on, with a
     * warning: a register that stops selling whenever the network drops costs more than a
     * negative stock.
     *
     * @param {Object} order the order about to be paid
     * @returns {Promise<Boolean>} false if the payment must be refused
     */
    async checkOrderStock(order) {
        if (!this.config.stock_block || !order || this._isOrderCharged(order)) {
            return true;
        }
        const lines = this._getStockCheckLines(order);
        if (!lines.some((line) => line.qty > 0)) {
            return true;
        }
        let shortages = [];
        // Digits typed just before the button are lost if they wait for the answer in the buffer
        this.numberBuffer.capture();
        // No other tap, and no way back to the products, while the server answers
        this.env.services.ui.block();
        try {
            shortages = await this._fetchStockShortages(order, lines);
        } catch (error) {
            console.info("The stock of the order could not be checked", error);
            this.notification.add(_t("The stock could not be checked on the server. The sale goes on without it."), {
                type: "warning",
            });
            return true;
        } finally {
            this.env.services.ui.unblock();
        }
        if (!shortages.length) {
            return true;
        }
        // The next digit typed by the cashier replaces the quantity instead of extending it
        this.numberBuffer.reset();
        this.dialog.add(StockShortageDialog, {shortages});
        return false;
    },

    // Once a terminal, a QR code or an online payment has taken the money, refusing the order
    // would leave the customer charged and without a receipt.
    _isOrderCharged(order) {
        return order.payment_ids.some((payment) => payment.getPaymentStatus() === "done");
    },

    _getStockCheckLines(order) {
        return order.lines.map((line) => ({
            product_id: line.product_id.id,
            qty: line.getQuantity(),
            attribute_value_ids: (line.attribute_value_ids || []).map((value) => value.id),
            // Only with pos_sale installed
            sale_order_line_id: line.sale_order_line_id?.id || false,
        }));
    },

    async _fetchStockShortages(order, lines) {
        // An order that was never saved on the server has a local id, not a number
        const orderId = order.isSynced ? order.id : false;
        let timer = null;
        const timeout = new Promise((resolve, reject) => {
            timer = setTimeout(() => reject(new Error("Stock check timeout")), STOCK_CHECK_TIMEOUT);
        });
        try {
            return await Promise.race([
                this.data.call("pos.config", "check_pos_stock", [[this.config.id], lines, orderId]),
                timeout,
            ]);
        } finally {
            clearTimeout(timer);
        }
    },

    async pay() {
        if (!this.config.stock_block) {
            return await super.pay(...arguments);
        }
        // A second tap while the server answers must not open a second dialog
        if (this._payStockCheck) {
            return;
        }
        const order = this.getOrder();
        this._payStockCheck = true;
        try {
            if (!(await this.checkOrderStock(order)) || this.getOrder()?.uuid !== order.uuid) {
                return;
            }
        } finally {
            this._payStockCheck = false;
        }
        return await super.pay(...arguments);
    },

    /**
     * The fast payment buttons skip the payment screen and add the payment line before the
     * validation, so the check has to come first.
     */
    async validateOrderFast() {
        if (!this.config.stock_block) {
            return await super.validateOrderFast(...arguments);
        }
        if (this._payStockCheck) {
            return;
        }
        const order = this.getOrder();
        this._payStockCheck = true;
        try {
            if (!(await this.checkOrderStock(order)) || this.getOrder()?.uuid !== order.uuid) {
                return;
            }
            this._stockCheckedOrderUuid = order.uuid;
            return await super.validateOrderFast(...arguments);
        } finally {
            this._payStockCheck = false;
            this._stockCheckedOrderUuid = null;
        }
    },
});

patch(OrderPaymentValidation.prototype, {
    async validateOrder() {
        const justChecked = this.pos._stockCheckedOrderUuid === this.orderUuid;
        if (!justChecked && !(await this.pos.checkOrderStock(this.order))) {
            return false;
        }
        return await super.validateOrder(...arguments);
    },
});

patch(PaymentScreen.prototype, {
    /**
     * With a terminal or a QR code the customer pays before the validation, so this is the
     * last moment when the payment can still be refused.
     */
    async sendPaymentRequest(line) {
        if (!this.pos.config.stock_block) {
            return await super.sendPaymentRequest(...arguments);
        }
        if (this.stockCheckRunning) {
            return;
        }
        this.stockCheckRunning = true;
        try {
            const allowed = await this.pos.checkOrderStock(this.currentOrder);
            // Compared by uuid: `line` is a reactive proxy, the lines of the order may not be.
            // It may be gone if the cashier deleted it while the server was answering.
            if (!allowed || !this.paymentLines.some((payment) => payment.uuid === line.uuid)) {
                return;
            }
        } finally {
            this.stockCheckRunning = false;
        }
        return await super.sendPaymentRequest(...arguments);
    },
});
