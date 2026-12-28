/** @odoo-module **/

import {PosOrder} from "@point_of_sale/app/models/pos_order";
import {PosOrderline} from "@point_of_sale/app/models/pos_order_line";
import {PosStore} from "@point_of_sale/app/services/pos_store";
import {TicketScreen} from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import {patch} from "@web/core/utils/patch";

/**
 * Since 19.0 the POS builds a line from `vals.product_tmpl_id`, not from
 * `vals.product_id` - the variant is derived from the template. Read the
 * template from whichever of the two the caller provided.
 */
function getProductTemplate(store, vals) {
    let template = vals.product_tmpl_id;
    if (typeof template === "number") {
        template = store.data.models["product.template"].get(template);
    }
    if (!template) {
        let product = vals.product_id;
        if (typeof product === "number") {
            product = store.data.models["product.product"].get(product);
        }
        template = product?.product_tmpl_id;
    }
    return template;
}

/** The extra product that goes with the product of `line`, if any. */
function getExtraProduct(line) {
    return line.product_id?.product_tmpl_id?.extra_product_id;
}

/** Quantity of the extra product that goes with `qty` of the product of `line`. */
function getExtraQty(line, qty) {
    return qty * (line.product_id.product_tmpl_id.extra_qty || 1);
}

/**
 * Share the extra products to return among the extra lines of a receipt.
 *
 * @param {PosOrderline[]} soldLines lines of the receipt
 * @param {PosOrderline} soldExtraLine the extra line, sold on the same receipt
 * @param {Function} getReturnedQty returned quantity of a sold line
 * @param {Number} refundableQty what can still be returned of the extra line
 * @returns {Number} quantity of the extra line to return with the products
 */
function getExtraQtyToRefund(soldLines, soldExtraLine, getReturnedQty, refundableQty) {
    let qty = 0;
    for (const line of soldLines) {
        if (getExtraProduct(line)?.id === soldExtraLine.product_id.id) {
            qty += getExtraQty(line, getReturnedQty(line));
        }
    }
    const rounded = soldExtraLine.product_id.uom_id?.round(qty) ?? qty;
    return Math.max(Math.min(rounded, refundableQty), 0);
}

patch(PosStore.prototype, {
    async addLineToCurrentOrder(vals, opt = {}, configure = true) {
        const line = await super.addLineToCurrentOrder(vals, opt, configure);
        // The main line was not added: configurator, lot or weight popup
        // cancelled, or a refund constraint refused it - no extra line either.
        if (!line) {
            return line;
        }

        const product_tmpl = getProductTemplate(this, vals);
        const extra_product_id = product_tmpl?.extra_product_id;

        // The extra product is only reachable when it is itself loaded in the
        // POS - it has to be available in the point of sale.
        if (extra_product_id?.product_tmpl_id) {
            const order = line.order_id || this.getOrder();
            const extra_line = order.add_extra_product(extra_product_id);
            if (!extra_line) {
                // The quantity comes from the lines the order actually holds
                // (weighed, negative in a return, merged with an existing
                // line), not from the quantity that was requested.
                const qty = order.getExtraProductDemand(extra_product_id);
                if (qty) {
                    await this.addLineToCurrentOrder({
                        product_tmpl_id: extra_product_id.product_tmpl_id,
                        product_id: extra_product_id,
                        qty: qty,
                        is_extra_line: true,
                    });
                    // Adding the extra line selected it: the next keys are
                    // meant for the product the cashier has just added.
                    this.selectOrderLine(order, line);
                }
            }
        }
        return line;
    },
});

patch(PosOrder.prototype, {
    /**
     * Quantity of `extra_product_id` that the main lines of the order ask for.
     *
     * The lines returned from a receipt are left out: their extra line is
     * returned from the same receipt, see `syncExtraRefundLines`.
     */
    getExtraProductDemand(extra_product_id) {
        let qty = 0;
        for (const line of this.lines) {
            if (!line.refunded_orderline_id && getExtraProduct(line)?.id === extra_product_id.id) {
                qty += getExtraQty(line, line.qty);
            }
        }
        return qty;
    },

    /**
     * The line generated for `extra_product_id`. A line of the same product
     * added by the cashier (e.g. empty bottles brought back) is not one.
     */
    getExtraProductLine(extra_product_id) {
        return (
            this.lines.find(
                (line) =>
                    line.is_extra_line && !line.refunded_orderline_id && line.product_id?.id === extra_product_id.id
            ) || false
        );
    },

    add_extra_product(extra_product_id) {
        const extra_line = this.getExtraProductLine(extra_product_id);
        if (extra_line !== false) {
            extra_line.setQuantity(this.getExtraProductDemand(extra_product_id), true);
        }
        return extra_line;
    },

    /**
     * In a return order, bring the returned extra lines in line with the
     * products returned from the same receipt.
     *
     * @param {PosOrder} soldOrder the receipt
     * @param {Object} extra_product_id
     * @returns {PosOrderline[]} the returned extra lines
     */
    syncExtraRefundLines(soldOrder, extra_product_id) {
        const isFromReceipt = (line) => line.refunded_orderline_id?.order_id?.uuid === soldOrder.uuid;
        const extraLines = this.lines.filter(
            (line) =>
                isFromReceipt(line) &&
                line.refunded_orderline_id.is_extra_line &&
                line.product_id.id === extra_product_id.id
        );
        const getReturnedQty = (soldLine) =>
            this.lines
                .filter((line) => line.refunded_orderline_id?.uuid === soldLine.uuid)
                .reduce((sum, line) => sum - line.qty, 0);
        for (const line of extraLines) {
            const sold = line.refunded_orderline_id;
            // `refundedQty` already counts this very line.
            const refundableQty = sold.qty - sold.refundedQty - line.qty;
            const qty = getExtraQtyToRefund(soldOrder.lines, sold, getReturnedQty, refundableQty);
            if (line.qty !== -qty) {
                // For the same reason, free the present quantity first.
                line.setQuantity(0, true);
                if (qty) {
                    line.setQuantity(-qty, true);
                }
            }
        }
        return extraLines;
    },

    removeOrderline(line, deep = true) {
        // The extra products of the removed lines; the deletion does not go
        // through setQuantity, so their quantity has to be synchronised here.
        const removed_lines = deep ? line.getAllLinesInCombo() : [line];
        const extra_products = removed_lines
            .filter((removed) => !removed.refunded_orderline_id)
            .map(getExtraProduct)
            .filter((extra_product_id) => extra_product_id?.id);
        const refunds = removed_lines
            .filter((removed) => removed.refunded_orderline_id && getExtraProduct(removed)?.id)
            .map((removed) => [removed.refunded_orderline_id.order_id, getExtraProduct(removed)]);
        const res = super.removeOrderline(line, deep);
        for (const extra_product_id of extra_products) {
            const extra_line = this.getExtraProductLine(extra_product_id);
            if (!extra_line) {
                continue;
            }
            if (this.getExtraProductDemand(extra_product_id)) {
                this.add_extra_product(extra_product_id);
            } else {
                // No main line asks for it any more: drop the generated line.
                super.removeOrderline(extra_line);
            }
        }
        for (const [soldOrder, extra_product_id] of refunds) {
            if (!soldOrder) {
                continue;
            }
            for (const extra_line of this.syncExtraRefundLines(soldOrder, extra_product_id)) {
                if (!extra_line.qty) {
                    super.removeOrderline(extra_line);
                }
            }
        }
        return res;
    },
});

patch(PosOrderline.prototype, {
    setQuantity(quantity, keep_price) {
        const res = super.setQuantity(quantity, keep_price);
        const extra_product_id = getExtraProduct(this);
        if (extra_product_id) {
            const soldLine = this.refunded_orderline_id;
            if (!soldLine) {
                this.order_id.add_extra_product(extra_product_id);
            } else if (soldLine.order_id) {
                this.order_id.syncExtraRefundLines(soldLine.order_id, extra_product_id);
            }
        }
        return res;
    },

    /** The generated line and the lines added by the cashier stay apart. */
    canBeMergedWith(orderline) {
        if (Boolean(this.is_extra_line) !== Boolean(orderline.is_extra_line)) {
            return false;
        }
        return super.canBeMergedWith(...arguments);
    },
});

patch(TicketScreen.prototype, {
    /** The quantity to return of a product also sets the one of its extra line. */
    _onUpdateSelectedOrderline() {
        const order = this.getSelectedOrder();
        // Read it first: a fully returned line moves the selection to the next one.
        const selectedId = this.getSelectedOrderlineId();
        const selected = order?.lines.find((line) => line.id === selectedId);
        const res = super._onUpdateSelectedOrderline(...arguments);
        if (selected) {
            this._setExtraToRefund(order, selected.getAllLinesInCombo());
        }
        return res;
    },

    _setExtraToRefund(order, changedLines) {
        const extraProductIds = new Set(changedLines.map((line) => getExtraProduct(line)?.id));
        const getReturnedQty = (line) => {
            const detail = this.getToRefundDetail(line);
            // Already in another return order: its extra line is there too.
            return detail.destination_order_uuid ? 0 : detail.qty;
        };
        for (const line of order.lines) {
            if (!line.is_extra_line || line.refunded_orderline_id || !extraProductIds.has(line.product_id.id)) {
                continue;
            }
            const detail = this.getToRefundDetail(line);
            if (!detail.destination_order_uuid) {
                detail.qty = getExtraQtyToRefund(order.lines, line, getReturnedQty, line.qty - line.refundedQty);
            }
        }
    },
});
