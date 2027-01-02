import {registry} from "@web/core/registry";

const SIDEBAR = "#wsale_products_attributes_collapse";
const OFFCANVAS = "#o_wsale_offcanvas";

const assert = (condition, message) => {
    if (!condition) {
        throw new Error(message);
    }
};
// The mark on the page is lost when the page is loaded again
const markPage = () => ({
    content: "Mark the page",
    trigger: "#o_wsale_container",
    run: () => {
        document.body.classList.add("tb_same_page");
    },
});
const product = (name) => `#o_wsale_products_grid .oe_product:contains("${name}")`;
const noProduct = (name) => `#o_wsale_products_grid:not(:has(.oe_product:contains("${name}")))`;
const samePage = (selector) => ({content: `Same page: ${selector}`, trigger: `body.tb_same_page ${selector}`});
const tick = (root, name) => ({
    content: `Select ${name}`,
    trigger: `${root} label:contains("${name}")`,
    run: "click",
});
const ticked = (root, name) => samePage(`${root} .form-check:contains("${name}") input:checked`);

registry.category("web_tour.tours").add("tb_shop_filter_no_reload", {
    steps: () => [
        markPage(),
        {
            content: "Keep the history length",
            trigger: product("TB Red shirt"),
            run: () => {
                document.body.dataset.historyLength = window.history.length;
            },
        },
        tick(SIDEBAR, "TB Red"),
        samePage(noProduct("TB Blue shirt")),
        samePage(product("TB Red shirt")),
        ticked(SIDEBAR, "TB Red"),
        // The faceted values come with the new content
        samePage(`${SIDEBAR}:not(:has(label:contains("TB Large")))`),
        {
            content: "Address, focus and announced result",
            trigger: "#o_wsale_container",
            run: () => {
                assert(window.location.search.includes("attribute_values="), "The address has no filter");
                assert(
                    document.activeElement.matches(`${SIDEBAR} input[name="attribute_value"]:checked`),
                    "The focus is not on the selected value"
                );
                const status = document.querySelector(".o_wsale_products_page > [role='status']").textContent;
                assert(status === "Products found: 1", `Wrong status: ${status}`);
                assert(!document.querySelector("#o_wsale_container[aria-busy]"), "Still busy");
            },
        },
        // The interactions work on the new content
        tick(SIDEBAR, "TB Blue"),
        samePage(product("TB Blue shirt")),
        samePage(product("TB Red shirt")),
        ticked(SIDEBAR, "TB Blue"),
        {
            content: "One history entry per selection, then back",
            trigger: "#o_wsale_container",
            run: () => {
                const added = window.history.length - Number(document.body.dataset.historyLength);
                assert(added === 2, `${added} history entries`);
                window.history.back();
            },
        },
        samePage(noProduct("TB Blue shirt")),
        ticked(SIDEBAR, "TB Red"),
        {
            content: "Back to the unfiltered list",
            trigger: "#o_wsale_container",
            run: () => window.history.back(),
        },
        samePage(product("TB Blue shirt")),
        samePage(`${SIDEBAR}:not(:has(input:checked))`),
        {
            content: "Forward",
            trigger: "#o_wsale_container",
            run: () => window.history.forward(),
        },
        samePage(noProduct("TB Blue shirt")),
        ticked(SIDEBAR, "TB Red"),
        // Tags
        tick(SIDEBAR, "TB Promo"),
        samePage("#products_grid:has(.tb_shop_filter_status:contains('Products found: 0'):not(:visible))"),
    ],
});

registry.category("web_tour.tours").add("tb_shop_filter_no_reload_quick", {
    steps: () => [
        markPage(),
        {
            content: "Price and colour selected before the first answer arrives",
            trigger: `${SIDEBAR} label:contains("TB Red")`,
            run: () => {
                const range = document.querySelector("#products_grid_before input[type='range'].original");
                range.valueHigh = 60;
                range.dispatchEvent(new CustomEvent("newRangeValue", {bubbles: true}));
                const labels = [...document.querySelectorAll(`${SIDEBAR} label`)];
                labels.find((label) => label.textContent.trim() === "TB Red").click();
                labels.find((label) => label.textContent.trim() === "TB Blue").click();
            },
        },
        ticked(SIDEBAR, "TB Red"),
        ticked(SIDEBAR, "TB Blue"),
        samePage(noProduct("TB Blue shirt")),
        samePage(product("TB Red shirt")),
        {
            content: "Both selections are in the address",
            trigger: "#o_wsale_container",
            run: () => {
                const params = new URLSearchParams(window.location.search);
                assert(params.get("max_price") === "60", `max_price=${params.get("max_price")}`);
                assert(params.getAll("attribute_values").length === 1, "No attribute in the address");
            },
        },
        {
            content: "Price selected while a colour is removed",
            trigger: `${SIDEBAR} label:contains("TB Blue")`,
            run: () => {
                const labels = [...document.querySelectorAll(`${SIDEBAR} label`)];
                labels.find((label) => label.textContent.trim() === "TB Blue").click();
                const range = document.querySelector("#products_grid_before input[type='range'].original");
                range.valueHigh = parseFloat(range.max);
                range.dispatchEvent(new CustomEvent("newRangeValue", {bubbles: true}));
            },
        },
        samePage(`${SIDEBAR}:not(:has(.form-check:contains("TB Blue") input:checked))`),
        {
            content: "The price is gone, the colour change is kept",
            trigger: "#o_wsale_container:not([aria-busy])",
            run: () => {
                const params = new URLSearchParams(window.location.search);
                assert(!params.has("max_price"), "max_price is still in the address");
                assert(!params.get("attribute_values").includes(","), "The removed colour is still in the address");
            },
        },
    ],
});

registry.category("web_tour.tours").add("tb_shop_filter_no_reload_mobile", {
    steps: () => [
        markPage(),
        {
            content: "Open the filters panel",
            trigger: "button[data-bs-target='#o_wsale_offcanvas']",
            run: "click",
        },
        {trigger: `${OFFCANVAS}.show:not(.showing)`},
        {
            content: "Unfold the colours, folded by the shop when the panel opens",
            trigger: `${OFFCANVAS} .accordion-button.collapsed:contains("TB Colour")`,
            run: "click",
        },
        {trigger: `${OFFCANVAS} .accordion-collapse.show:contains("TB Red")`},
        tick(OFFCANVAS, "TB Red"),
        ticked(`${OFFCANVAS}.show`, "TB Red"),
        samePage(`${OFFCANVAS}.show:not(:has(label:contains("TB Large")))`),
        tick(OFFCANVAS, "TB Blue"),
        ticked(`${OFFCANVAS}.show`, "TB Blue"),
        {
            content: "Only one backdrop, and the panel can be closed",
            trigger: `${OFFCANVAS} .btn-close`,
            run: (helpers) => {
                assert(document.querySelectorAll(".offcanvas-backdrop").length === 1, "Wrong number of backdrops");
                helpers.click();
            },
        },
        samePage(`#wrapwrap:not(:has(${OFFCANVAS}.show))`),
        samePage(product("TB Blue shirt")),
        {
            content: "No backdrop left",
            trigger: "body:not(:has(.offcanvas-backdrop))",
        },
    ],
});

registry.category("web_tour.tours").add("tb_shop_filter_no_reload_collapsible", {
    steps: () => [
        markPage(),
        {
            content: "Fold the colours",
            trigger: `${SIDEBAR} .accordion-button:not(.collapsed):contains("TB Colour")`,
            run: "click",
        },
        {trigger: `${SIDEBAR} .accordion-collapse:not(.show):not(.collapsing):contains("TB Red"):not(:visible)`},
        {
            content: "Select a size in the dropdown list",
            trigger: `${SIDEBAR} select[name="attribute_value"]`,
            run: (helpers) => {
                helpers.anchor.focus();
                helpers.selectByLabel("TB Small");
            },
        },
        samePage(noProduct("TB Blue shirt")),
        samePage(`${SIDEBAR} .accordion-button.collapsed[aria-expanded="false"]:contains("TB Colour")`),
        {
            content: "The dropdown list keeps its value and the focus",
            trigger: `${SIDEBAR} select[name="attribute_value"]`,
            run: ({anchor}) => {
                const label = anchor.selectedOptions[0].textContent.trim();
                assert(label === "TB Small", `Selected: ${label}`);
                assert(document.activeElement === anchor, "The focus is lost");
            },
        },
    ],
});

registry.category("web_tour.tours").add("tb_shop_filter_no_reload_fallback", {
    steps: () => [
        markPage(),
        {
            content: "The server refuses the request",
            trigger: "#o_wsale_container",
            run: () => {
                const originalFetch = window.fetch;
                window.fetch = (resource, ...args) =>
                    String(resource).startsWith("/shop")
                        ? Promise.resolve(new Response("Too many requests", {status: 429}))
                        : originalFetch(resource, ...args);
            },
        },
        {...tick(SIDEBAR, "TB Red"), expectUnloadPage: true},
        {trigger: `body:not(.tb_same_page) ${SIDEBAR} .form-check:contains("TB Red") input:checked`},
        {trigger: noProduct("TB Blue shirt")},
    ],
});

registry.category("web_tour.tours").add("tb_shop_filter_reload", {
    steps: () => [
        markPage(),
        {...tick(SIDEBAR, "TB Red"), expectUnloadPage: true},
        {trigger: `body:not(.tb_same_page) ${SIDEBAR} .form-check:contains("TB Red") input:checked`},
        {trigger: noProduct("TB Blue shirt")},
    ],
});
