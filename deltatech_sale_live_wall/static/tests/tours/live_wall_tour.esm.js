import {rpc} from "@web/core/network/rpc";
import {registry} from "@web/core/registry";

let ordersBefore = 0;

const orders = () => Number(document.querySelector(".o_live_wall_orders dd").textContent);

registry.category("web_tour.tours").add("deltatech_sale_live_wall_tour", {
    steps: () => [
        {
            content: "The wall fills the page, with the target of the month",
            trigger: "body:not(:has(.o_main_navbar)) .o_live_wall:has(.o_live_wall_target)",
            async run() {
                // Let the figures finish counting up
                await new Promise((resolve) => setTimeout(resolve, 2000));
                ordersBefore = orders();
                const [id] = await rpc("/web/dataset/call_kw", {
                    model: "sale.order",
                    method: "search",
                    args: [[["client_order_ref", "=", "LIVE-WALL-TOUR"]]],
                    kwargs: {},
                });
                await rpc("/web/dataset/call_kw", {
                    model: "sale.order",
                    method: "action_confirm",
                    args: [[id]],
                    kwargs: {},
                });
                // The bus does not deliver inside a test transaction: coming back to the page reads too
                document.dispatchEvent(new Event("visibilitychange"));
            },
        },
        {
            content: "The order is celebrated, with the amount",
            trigger: ".o_live_wall_celebration .o_live_wall_number:contains(/4.?321/)",
        },
        {
            content: "Close the celebration",
            trigger: ".o_live_wall_celebration",
            run: "click",
        },
        {
            content: "The figures have changed, once",
            trigger: ".o_live_wall:not(:has(.o_live_wall_celebration)) .o_live_wall_latest li:contains(/4.?321/)",
            async run() {
                await new Promise((resolve) => setTimeout(resolve, 2000));
                if (orders() !== ordersBefore + 1) {
                    throw new Error(`Expected ${ordersBefore + 1} orders, found ${orders()}`);
                }
                if (document.body.textContent.includes("Secret Customer")) {
                    throw new Error("The customer must not appear on the wall");
                }
            },
        },
        {
            content: "Another period",
            trigger: ".o_live_wall_periods button[data-period=today]",
            run: "click",
        },
        {
            content: "The target belongs to the month",
            trigger: ".o_live_wall:not(:has(.o_live_wall_target)) button[data-period=today][aria-pressed=true]",
        },
        {
            content: "Back to Odoo",
            trigger: ".o_live_wall_close",
            run: "click",
        },
        {
            trigger: ".o_main_navbar",
        },
    ],
});
