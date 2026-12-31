# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import io

from PIL import Image

from odoo import Command
from odoo.tests import HttpCase, tagged
from odoo.tools.binary import BinaryBytes

CATALOG_JS = """
(async () => {
    const waitFor = async (check, what) => {
        for (let i = 0; i < 200; i++) {
            const result = check();
            if (result) {
                return result;
            }
            await new Promise((resolve) => setTimeout(resolve, 100));
        }
        throw new Error(`Timeout: ${what}`);
    };
    const cards = () => [...document.querySelectorAll(".o_kanban_record:not(.o_kanban_ghost)")];
    const card = (name) => cards().find((el) => el.textContent.includes(name));
    const header = (name) =>
        [...document.querySelectorAll(".o_search_panel_category_value header")].find((el) =>
            el.textContent.trim().startsWith(name)
        );

    // the catalog is opened as the order button does it, without the order form: that form asks
    // for widgets of modules which are not dependencies and would log warnings
    const env = await waitFor(() => odoo.__WOWL_DEBUG__?.root?.env, "web client");
    const action = await env.services.orm.call("sale.order", "action_add_from_catalog", [[ORDER_ID]], {
        context: {child_field: "order_line"},
    });
    await env.services.action.doAction(action);
    await waitFor(() => card("TSTUI Other"), "catalog cards");
    // the parent category keeps the products of its sub-categories
    const parent = await waitFor(() => header("TSTUI Parent"), "parent category");
    await waitFor(
        () =>
            document
                .querySelector("section.o_search_panel_category header")
                ?.textContent.includes("Website Category"),
        "website category section title"
    );
    parent.click();
    await waitFor(() => !card("TSTUI Other") && card("TSTUI Child Product"), "filtered cards");

    const img = await waitFor(
        () => card("TSTUI Child Product").querySelector(".o_field_image_catalog_zoom img"),
        "card image"
    );
    img.click();
    await waitFor(() => document.querySelector(".modal img[src*='image_1920']"), "zoom dialog");
    if (document.querySelector(".o_kanban_record.o_product_added")) {
        throw new Error("The click on the image added the product to the order");
    }
    console.log("test successful");
})();
"""


@tagged("post_install", "-at_install")
class TestSaleCatalogWebsiteUi(HttpCase):
    def test_catalog_category_tree_and_image_zoom(self):
        buffer = io.BytesIO()
        Image.new("RGB", (256, 256), "red").save(buffer, "PNG")
        category = self.env["product.public.category"]
        parent = category.create({"name": "TSTUI Parent"})
        child = category.create({"name": "TSTUI Child", "parent_id": parent.id})
        other = category.create({"name": "TSTUI Another"})
        self.env["product.product"].create(
            [
                {
                    "name": "TSTUI Child Product",
                    "image_1920": BinaryBytes(buffer.getvalue()),
                    "public_categ_ids": [Command.set(child.ids)],
                },
                {"name": "TSTUI Other", "public_categ_ids": [Command.set(other.ids)]},
            ]
        )
        partner = self.env["res.partner"].create({"name": "TSTUI Customer"})
        order = self.env["sale.order"].create({"partner_id": partner.id})
        self.browser_js(
            "/odoo",
            CATALOG_JS.replace("ORDER_ID", str(order.id)),
            ready="!!odoo.__WOWL_DEBUG__?.root?.env",
            login="admin",
        )
