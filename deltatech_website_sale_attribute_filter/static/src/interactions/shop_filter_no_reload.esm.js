import {Interaction} from "@web/public/interaction";
import {PriceRange} from "@website_sale/interactions/price_range";
import {STORAGE_KEY} from "@deltatech_website_sale_attribute_filter/interactions/attribute_filter_state.esm";
import {WebsiteSale} from "@website_sale/interactions/website_sale";
import {patch} from "@web/core/utils/patch";
import {redirect} from "@web/core/utils/urls";
import {registry} from "@web/core/registry";
import wSaleUtils from "@website_sale/js/website_sale_utils";

const CONTAINER = "#o_wsale_container";
const OFFCANVAS = "#o_wsale_offcanvas";
const OFFCANVAS_IN_CONTAINER = `${CONTAINER} > ${OFFCANVAS}`;
const PRICE_PARAMS = ["min_price", "max_price"];

const pathOf = (url) => `${url.pathname}${url.search}`;

/**
 * The running interaction of the shop page, or null when the page has to reload
 * (option off on the website, or not the product list).
 */
let shopFilter = null;

/**
 * Updates the product list in place after a filter is selected.
 *
 * The same /shop address is requested as for the standard redirect and the full
 * page is received, so every module that extends the shop page keeps working.
 * Only the content of the shop container is replaced. Any unexpected answer
 * falls back to the standard redirect.
 *
 * The root is the parent of the container, because the interactions of the
 * container are stopped and started again at each update.
 */
export class ShopFilterNoReload extends Interaction {
    static selector = ".o_wsale_products_page";
    static selectorHas = `${CONTAINER}[data-shop-filter-no-reload]`;

    setup() {
        this.abortController = null;
        this.pendingUrl = null;
        this.shownPath = pathOf(window.location);
    }

    start() {
        this.liveRegion = document.createElement("div");
        this.liveRegion.className = "visually-hidden";
        this.liveRegion.setAttribute("role", "status");
        this.insert(this.liveRegion, this.el);
        this.addListener(window, "popstate", this.onPopState);
        shopFilter = this;
    }

    destroy() {
        this.abortController?.abort();
        if (shopFilter === this) {
            shopFilter = null;
        }
    }

    get container() {
        return this.el.querySelector(CONTAINER);
    }

    onPopState(ev) {
        // Entries without our mark belong to anchors or to other scripts
        if (!ev.state?.shopFilter) {
            return;
        }
        if (this.pendingUrl || pathOf(window.location) !== this.shownPath) {
            this.load(new URL(window.location.href), {fromHistory: true});
        }
    }

    /**
     * The filters on screen do not know yet about a selection still loading, so
     * the parameters that the new selection does not set are taken from it.
     *
     * @param {URL} url
     */
    selectFilters(url) {
        for (const name of PRICE_PARAMS) {
            const value = this.pendingUrl?.searchParams.get(name);
            if (value) {
                url.searchParams.set(name, value);
            }
        }
        this.load(url);
    }

    /**
     * @param {URL} url
     */
    selectPrice(url) {
        if (this.pendingUrl) {
            const pending = new URL(this.pendingUrl);
            for (const name of PRICE_PARAMS) {
                pending.searchParams.delete(name);
                if (url.searchParams.has(name)) {
                    pending.searchParams.set(name, url.searchParams.get(name));
                }
            }
            url = pending;
        }
        this.load(url);
    }

    /**
     * @param {URL} url
     * @param {Object} [options]
     * @param {Boolean} [options.fromHistory] the address is already in the browser history
     */
    async load(url, {fromHistory = false} = {}) {
        this.abortController?.abort();
        const abortController = new AbortController();
        this.abortController = abortController;
        this.pendingUrl = url;
        this.container.setAttribute("aria-busy", "true");
        this.el.querySelector(".o_wsale_products_grid_table_wrapper")?.classList.add("opacity-50");
        try {
            const page = await this.fetchPage(url, abortController.signal);
            if (abortController.signal.aborted) {
                return;
            }
            this.replaceContent(page);
            this.updateHistory(url, fromHistory);
            this.pendingUrl = null;
            // After the history: the tracking interactions read the page address
            const interactions = this.services["public.interactions"];
            await interactions.startInteractions(this.container);
        } catch (error) {
            if (abortController.signal.aborted) {
                return;
            }
            console.info("Shop filters: the page is loaded again.", error);
            redirect(pathOf(url));
        }
    }

    /**
     * @param {URL} url
     * @param {AbortSignal} signal
     * @returns {Promise<Document>}
     */
    async fetchPage(url, signal) {
        const response = await fetch(pathOf(url), {signal});
        // For example 429 with a verification page, or a redirect to the login page
        if (!response.ok || response.redirected) {
            throw new Error(`Unexpected answer ${response.status}`);
        }
        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        const hasOffcanvas = (root) => Boolean(root.querySelector(OFFCANVAS_IN_CONTAINER));
        if (!page.querySelector(CONTAINER) || hasOffcanvas(page) !== hasOffcanvas(this.el)) {
            throw new Error("The answer is not the product list");
        }
        return page;
    }

    updateHistory(url, fromHistory) {
        const path = pathOf(url);
        if (!fromHistory && path !== this.shownPath) {
            // `skipRouteChange`: the Odoo router must ignore these entries
            const state = {shopFilter: true, skipRouteChange: true};
            window.history.replaceState({...window.history.state, ...state}, "");
            window.history.pushState(state, "", path);
        }
        this.shownPath = path;
    }

    /**
     * @param {Document} page
     */
    replaceContent(page) {
        const container = this.container;
        const newContainer = page.querySelector(CONTAINER);
        const uiState = this.readUiState(container);

        this.services["public.interactions"].stopInteractions(container);

        // The off-canvas element itself stays in place: Bootstrap keeps its open state on it
        const offcanvas = this.el.querySelector(OFFCANVAS_IN_CONTAINER);
        const newOffcanvas = page.querySelector(OFFCANVAS_IN_CONTAINER);
        if (offcanvas) {
            offcanvas.replaceChildren(...newOffcanvas.childNodes);
            for (const node of [...container.childNodes]) {
                // Bootstrap adds the backdrop of the open panel next to it
                if (node !== offcanvas && !node.classList?.contains("offcanvas-backdrop")) {
                    node.remove();
                }
            }
            const nodes = [...newContainer.childNodes];
            const position = nodes.indexOf(newOffcanvas);
            offcanvas.before(...nodes.slice(0, position));
            offcanvas.after(...nodes.slice(position + 1));
        } else {
            container.replaceChildren(...newContainer.childNodes);
        }
        for (const {name, value} of newContainer.attributes) {
            if (name.startsWith("data-")) {
                container.setAttribute(name, value);
            }
        }
        container.removeAttribute("aria-busy");

        document.title = page.title;
        this.updateLanguageLinks(page);
        this.restoreUiState(container, uiState);
        // The state was saved for a reload that does not take place anymore
        try {
            sessionStorage.removeItem(STORAGE_KEY);
        } catch {
            // SessionStorage unavailable: nothing was saved
        }
        this.liveRegion.textContent = container.querySelector(".tb_shop_filter_status")?.textContent.trim() || "";
    }

    /**
     * The language selector is outside the container and holds the page address.
     */
    updateLanguageLinks(page) {
        for (const link of document.querySelectorAll("a.js_change_lang[data-url_code]")) {
            const code = CSS.escape(link.dataset.url_code);
            const newLink = page.querySelector(`a.js_change_lang[data-url_code="${code}"]`);
            if (newLink) {
                link.setAttribute("href", newLink.getAttribute("href"));
            }
        }
    }

    /**
     * The attribute filters are rendered twice (sidebar and off-canvas), some with
     * the same ids, so each element is identified together with its rendering.
     */
    scopeOf(el) {
        return el.closest(OFFCANVAS) ? "offcanvas" : "page";
    }

    findInScope(container, scope, selector) {
        return [...container.querySelectorAll(selector)].find((el) => this.scopeOf(el) === scope);
    }

    readUiState(container) {
        const collapses = [...container.querySelectorAll(".accordion-collapse[id]")].map((el) => {
            const scope = this.scopeOf(el);
            const button = this.findInScope(container, scope, this.toggleSelector(el.id));
            return {
                id: el.id,
                scope,
                shown: el.classList.contains("show") || el.classList.contains("collapsing"),
                viewMoreLabel: button?.matches(".o_wsale_view_more_btn") ? button.textContent : null,
            };
        });
        const scrolls = [...container.querySelectorAll("[id]")]
            .filter((el) => el.scrollTop > 0)
            .map((el) => ({id: el.id, scope: this.scopeOf(el), top: el.scrollTop}));
        return {collapses, scrolls, focus: this.readFocus(container), scrollY: window.scrollY};
    }

    toggleSelector(id) {
        return `[data-bs-toggle="collapse"][data-bs-target="#${CSS.escape(id)}"]`;
    }

    readFocus(container) {
        const el = document.activeElement;
        if (!el || !container.contains(el)) {
            return null;
        }
        let selector = null;
        if (el.matches("select[name='attribute_value']")) {
            // The values are `<attribute id>-<value id>`
            const option = [...el.options].find((opt) => opt.value);
            selector = option && `select:has(option[value^="${option.value.split("-")[0]}-"])`;
        } else if (el.matches("form.js_attributes input[name]")) {
            selector = `form.js_attributes input[name="${el.name}"][value="${CSS.escape(el.value)}"]`;
        } else if (el.matches("#o_wsale_price_range_option input[type='range']")) {
            selector = "#o_wsale_price_range_option input[type='range']";
        }
        return selector && {selector, scope: this.scopeOf(el)};
    }

    restoreUiState(container, {collapses, scrolls, focus, scrollY}) {
        for (const {id, scope, shown, viewMoreLabel} of collapses) {
            const el = this.findInScope(container, scope, `#${CSS.escape(id)}`);
            if (!el) {
                continue;
            }
            el.classList.toggle("show", shown);
            const button = this.findInScope(container, scope, this.toggleSelector(id));
            if (button) {
                button.classList.toggle("collapsed", !shown);
                button.setAttribute("aria-expanded", shown ? "true" : "false");
                if (viewMoreLabel !== null) {
                    button.textContent = viewMoreLabel;
                }
            }
        }
        if (focus) {
            this.findInScope(container, focus.scope, focus.selector)?.focus({preventScroll: true});
        }
        for (const {id, scope, top} of scrolls) {
            const el = this.findInScope(container, scope, `#${CSS.escape(id)}`);
            if (el) {
                el.scrollTop = top;
            }
        }
        window.scrollTo({top: scrollY, behavior: "instant"});
    }
}

patch(WebsiteSale.prototype, {
    /**
     * Same address as the standard method, which only offers the redirect.
     */
    onChangeAttribute(ev) {
        if (!shopFilter) {
            return super.onChangeAttribute(...arguments);
        }
        const form = wSaleUtils.getClosestProductForm(ev.currentTarget);
        const attributeValues = new Map();
        const tags = new Set();
        const url = new URL(form.action);
        for (const filter of form.querySelectorAll("input:checked, select")) {
            if (filter.value) {
                this._applyFilter(filter, url.searchParams, attributeValues, tags);
            }
        }
        for (const [attributeId, valueIds] of attributeValues) {
            url.searchParams.append("attribute_values", `${attributeId}-${[...valueIds].join(",")}`);
        }
        if (tags.size) {
            url.searchParams.set("tags", [...tags].join(","));
        }
        shopFilter.selectFilters(url);
    },
});

patch(PriceRange.prototype, {
    onPriceRangeSelected(ev) {
        if (!shopFilter) {
            return super.onPriceRangeSelected(...arguments);
        }
        const range = ev.currentTarget;
        const url = new URL(range.dataset.url, window.location.origin);
        if (parseFloat(range.min) !== range.valueLow) {
            url.searchParams.set("min_price", range.valueLow);
        }
        if (parseFloat(range.max) !== range.valueHigh) {
            url.searchParams.set("max_price", range.valueHigh);
        }
        shopFilter.selectPrice(url);
    },
});

registry
    .category("public.interactions")
    .add("deltatech_website_sale_attribute_filter.shop_filter_no_reload", ShopFilterNoReload);
