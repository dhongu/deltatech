/** @odoo-module **/

import {Component, t, useProps} from "@odoo/owl";
import {Dialog} from "@web/core/dialog/dialog";
import {usePos} from "@point_of_sale/app/hooks/pos_hook";

export class StockShortageDialog extends Component {
    static template = "deltatech_pos_stock.StockShortageDialog";
    static components = {Dialog};

    props = useProps({
        shortages: t.array(),
        close: t.function(),
    });

    setup() {
        this.pos = usePos();
    }

    formatQty(qty) {
        return this.pos.formatProductQty(qty, false);
    }
}
