import {registry} from "@web/core/registry";

// The decimal separator depends on the language of the website
const netPrice = (units) => `.oe_price_without_tax .oe_currency_value:contains(/^${units}[.,]00$/)`;

registry.category("web_tour.tours").add("deltatech_website_price_without_tax_variant", {
    steps: () => [
        {trigger: netPrice(100)},
        {trigger: 'input[data-attribute-name="Size"][data-value-name="Large"]', run: "click"},
        {trigger: netPrice(200)},
        {trigger: 'input[data-attribute-name="Size"][data-value-name="Small"]', run: "click"},
        {trigger: netPrice(100)},
    ],
});
