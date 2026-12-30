# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots for the consultant sheet (RO, static/description/), for readme/USAGE.md (EN,
# static/description/en/) and the demo GIF (EN).
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_auto_reorder_rule_capacity,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_auto_reorder_rule_capacity:TestCapacityRulesScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

PARAM = "deltatech_auto_reorder_rule.dont_auto_create_rule"

# Applies the preview and shows the optional column "From Capacity" in the list of rules.
APPLY_AND_SHOW_COLUMN = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const wait = async (selector) => {
        for (let i = 0; i < 60 && !document.querySelector(selector); i++) await sleep(250);
        return document.querySelector(selector);
    };
    (await wait(".modal button[name='action_apply']")).click();
    await wait(".o_list_view .o_data_row");
    await sleep(1500);
    if (!document.querySelector(".o_list_table th[data-name='capacity_rule']")) {
        (await wait(".o_optional_columns_dropdown button, .o_optional_columns button")).click();
        (await wait("input[name='capacity_rule']")).click();
        await sleep(700);
        document.body.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true}));
        await sleep(400);
        if (document.querySelector(".o_optional_columns_dropdown, input[name='capacity_rule'].form-check-input")) {
            document.querySelector(".o_optional_columns button").click();
        }
        await sleep(700);
    }
}"""

# Opens the preview of the warehouse form.
OPEN_PREVIEW = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("button[name='action_capacity_rules']").click();
    for (let i = 0; i < 60 && !document.querySelector(".modal .o_data_row"); i++) await sleep(250);
    await sleep(800);
}"""

WIDEN_DIALOG = """() => {
    document.querySelector(".modal-dialog").classList.replace("modal-lg", "modal-xl");
    window.dispatchEvent(new Event("resize"));
}"""

# The GIF viewport is narrower than the one of the pictures.
WIDEN_GIF_DIALOG = """() => {
    document.querySelector(".modal-dialog").style.maxWidth = "1080px";
    window.dispatchEvent(new Event("resize"));
}"""

# The dialog opens at the default width, where the operation names are cut off: widen it for the picture.
WIDEN_PREVIEW = (
    "async () => { await ("
    + OPEN_PREVIEW
    + ")(); ("
    + WIDEN_DIALOG
    + ")(); await new Promise((r) => setTimeout(r, 1200)); }"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestCapacityRulesScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_auto_reorder_rule_capacity"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots is not available")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        assert company.currency_id.name == "RON"
        env = cls.env(context=dict(cls.env.context, lang="ro_RO"))
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in (
            "stock.group_stock_manager",
            "stock.group_stock_multi_locations",
            "stock.group_stock_multi_warehouses",
            "stock.group_adv_location",
        ):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
        # the rules are created by the administrator, as by a real user
        env = env(user=admin, context=dict(env.context, allowed_company_ids=company.ids))

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        if not warehouse:
            warehouse = env["stock.warehouse"].create({"name": "WH", "code": "WH", "company_id": company.id})
        warehouse.write({"name": "Depozit central", "code": "WH"})
        cls.warehouse_id = warehouse.id
        stock = warehouse.lot_stock_id

        route = env.ref("purchase_stock.route_warehouse0_buy")
        env["stock.route"].sudo().search([("use_this_for_auto_rules", "=", True)]).use_this_for_auto_rules = False
        route.sudo().use_this_for_auto_rules = True

        env["ir.config_parameter"].sudo().set_param(PARAM, "True")
        detergent, soap, towels, bags, gloves = env["product.product"].create(
            [
                {"name": name, "type": "consu", "is_storable": True}
                for name in ("Detergent 5 L", "Săpun 1 L", "Prosoape", "Saci 120 L", "Mănuși")
            ]
        )

        shelf_a1, shelf_a2, shelf_b1, shelf_c1 = env["stock.location"].create(
            [{"name": name, "location_id": stock.id} for name in ("Raft A1", "Raft A2", "Raft B1", "Raft C1")]
        )
        (shelf_a1 | shelf_a2).max_products_leaf = 40
        shelf_c1.max_products_leaf = 50
        category = env["stock.storage.category"].create(
            {
                "name": "Raft cutii mici",
                "allow_new_product": "mixed",
                "max_weight": 500,
                "company_id": company.id,
                "product_capacity_ids": [
                    Command.create({"product_id": soap.id, "quantity": 60}),
                    Command.create({"product_id": towels.id, "quantity": 30}),
                ],
            }
        )
        shelf_b1.storage_category_id = category
        cls.shelf_id = shelf_a1.id
        cls.category_id = category.id

        for product, location, quantity in (
            (detergent, shelf_a1, 25),
            (detergent, shelf_a2, 10),
            (soap, shelf_b1, 18),
            (towels, shelf_b1, 7),
            (bags, shelf_c1, 9),
        ):
            env["stock.quant"].sudo()._update_available_quantity(product, location, quantity)

        def rule(product, min_qty, max_qty, **values):
            return env["stock.warehouse.orderpoint"].create(
                {
                    "product_id": product.id,
                    "location_id": stock.id,
                    "warehouse_id": warehouse.id,
                    "company_id": company.id,
                    "product_min_qty": min_qty,
                    "product_max_qty": max_qty,
                    "route_id": route.id,
                    "trigger": "manual",
                    **values,
                }
            )

        # made from capacity earlier, when the product had a single shelf -> Update
        detergent_rule = rule(detergent, 10, 40, capacity_rule=True)
        detergent_rule.capacity_location_ids = shelf_a1
        rule(towels, 0, 0)  # empty rule -> taken over
        rule(bags, 5, 12)  # made by hand -> kept
        rule(gloves, 5, 20, capacity_rule=True)  # made from capacity, no shelf anymore -> Archive
        cls.rule_id = detergent_rule.id
        cls.env.flush_all()

    # ------------------------------------------------------------------
    def _url(self, action_xmlid, model, res_id):
        action = self.env.ref(action_xmlid).id
        return f"action={action}&model={model}&view_type=form&id={res_id}"

    def _warehouse_url(self):
        return self._url("stock.action_warehouse_form", "stock.warehouse", self.warehouse_id)

    def _shots_before(self):
        return [
            {
                "url": self._url("stock.action_location_form", "stock.location", self.shelf_id),
                "name": "01_locatie_capacitate.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": ["div[name='max_products_leaf']"],
            },
            {
                "url": self._url("stock.action_storage_category", "stock.storage.category", self.category_id),
                "name": "02_categorie_stocare.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Capacitate după produs", "en_US": "Capacity by Product"},
                "highlight": ["div[name='product_capacity_ids']"],
            },
            {
                "url": self._warehouse_url(),
                "name": "03_depozit_buton.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='action_capacity_rules']"],
            },
            {
                "url": self._warehouse_url(),
                "name": "04_previzualizare.png",
                "wait": "button[name='action_capacity_rules']",
                "eval": WIDEN_PREVIEW,
                "settle": 2000,
                "highlight": [
                    ".modal div[name='min_percent']",
                    ".modal th[data-name='operation']",
                    ".modal button[name='action_apply']",
                ],
            },
        ]

    def _shots_after(self):
        return [
            {
                "url": self._warehouse_url(),
                "name": "05_reguli_din_capacitate.png",
                "wait": "button[name='action_capacity_rules']",
                "eval": OPEN_PREVIEW.replace("await sleep(800);", "await sleep(300);")[:-1]
                + f"await ({APPLY_AND_SHOW_COLUMN})();"
                + "}",
                "settle": 2000,
                "highlight": [
                    "th[data-name='product_min_qty']",
                    "th[data-name='product_max_qty']",
                    "th[data-name='capacity_rule']",
                ],
            },
        ]

    def _shot_rule(self):
        return [
            {
                "url": self._url("stock.action_orderpoint", "stock.warehouse.orderpoint", self.rule_id),
                "name": "06_regula_din_capacitate.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='capacity_rule']", "div[name='capacity_location_ids']"],
            }
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots_before(), hide_systray=True, lang=lang)
        # shot 05 presses Apply; the form of shot 06 shows the rule after it
        self.capture_screenshots(self._shots_after() + self._shot_rule(), hide_systray=True, lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        return [
            {"goto": self._warehouse_url(), "wait": "button[name='action_capacity_rules']", "timeout": 60000},
            {"caption": "Shelves have a capacity; let the rules follow it", "hold": 1800},
            {
                "caption": "One button on the warehouse",
                "click": "button[name='action_capacity_rules']",
                "wait_after": ".modal .o_data_row",
                "hold": 800,
            },
            {
                "eval": WIDEN_GIF_DIALOG,
                "caption": "The preview shows each rule before and after",
                "move": ".modal th[data-name='operation']",
                "hold": 2500,
            },
            {
                "caption": "Rules made by hand are kept",
                "move": ".modal td[name='operation']:has-text('Made by hand')",
                "hold": 2000,
            },
            {
                "caption": "Apply, and minimum and maximum are set",
                "click": ".modal button[name='action_apply']",
                "wait_after": ".o_list_view .o_data_row",
                "hold": 1200,
            },
            {"move": "th[data-name='product_max_qty']", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
