/** @odoo-module **/

import {PosStore} from "@point_of_sale/app/services/pos_store";
import {patch} from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async processServerData() {
        await super.processServerData(...arguments);
        this.data.connectWebSocket("PRICE_SYNCHRONISATION", this._onPriceSynchronisation.bind(this));
    },

    // Pornit din product.template / product.product (deltatech_pos_price_sync/models/) de
    // fiecare dată când se schimbă list_price/standard_price. write_date-ul șablonului chiar
    // se schimbă, dar cât timp sesiunea POS rămâne deschisă loadInitialData() nu mai declanșează
    // niciun RPC (vezi pos_data_plugin.js), deci F5 nu ajută — trebuie împins explicit pe bus.
    // Costul liniei de comandă (getTotalCost) se citește din product.product.standard_price,
    // deci serverul trimite și variantele; le încărcăm pe amândouă (#4106).
    _onPriceSynchronisation(data) {
        const newData = {};
        for (const model of ["product.template", "product.product"]) {
            const records = data && data[model];
            if (records && records.length) {
                newData[model] = records;
            }
        }
        if (Object.keys(newData).length) {
            this.models.connectNewData(newData);
        }
    },
});
