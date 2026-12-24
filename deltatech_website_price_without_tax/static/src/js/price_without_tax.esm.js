import {WebsiteSale} from "@website_sale/interactions/website_sale";
import {patch} from "@web/core/utils/patch";

patch(WebsiteSale.prototype, {
    /**
     * Also update the price without tax when another variant is chosen.
     *
     * @override
     */
    _onChangeCombination(ev, parent, combination) {
        super._onChangeCombination(...arguments);
        const line = parent.querySelector(".oe_price_without_tax");
        const value = line?.querySelector(".oe_currency_value");
        if (!value) {
            return;
        }
        value.textContent = this._priceToStr(combination.list_price_without_tax, combination.currency_precision);
        line.classList.toggle("d-none", !combination.list_price_without_tax);
    },
});
