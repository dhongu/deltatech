/** @odoo-module **/

import {Component} from "@odoo/owl";
import {Dialog} from "@web/core/dialog/dialog";

export class StockShortageDialog extends Component {
    static template = "deltatech_pos_stock.StockShortageDialog";
    static components = {Dialog};
    static props = {
        shortages: Array,
        close: Function,
    };

    formatQty(qty) {
        return this.env.utils.formatProductQty(qty, false);
    }
}
