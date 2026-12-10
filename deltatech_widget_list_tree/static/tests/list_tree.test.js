/** @odoo-module **/
import {beforeEach, describe, expect, test} from "@odoo/hoot";
import {click, queryAllTexts} from "@odoo/hoot-dom";
import {animationFrame} from "@odoo/hoot-mock";
import {
    defineModels,
    editSearch,
    fields,
    models,
    mountView,
    toggleMenuItem,
    toggleSearchBarMenu,
    validateSearch,
    webModels,
} from "@web/../tests/web_test_helpers";
import "@deltatech_widget_list_tree/list_tree/list_tree_view.esm";

class Category extends models.Model {
    _name = "category";
    _parent_name = "parent_id";

    name = fields.Char();
    parent_id = fields.Many2one({relation: "category", string: "Parent"});
    amount = fields.Float({aggregator: "sum"});

    _records = [
        {id: 1, name: "All", parent_id: false, amount: 1},
        {id: 2, name: "Saleable", parent_id: 1, amount: 10},
        {id: 3, name: "Office", parent_id: 2, amount: 100},
        {id: 4, name: "Expenses", parent_id: 1, amount: 1000},
        {id: 5, name: "Internal", parent_id: false, amount: 5},
    ];

    _views = {
        form: `<form><field name="name"/></form>`,
    };
}

class Partner extends models.Model {
    _name = "partner";

    name = fields.Char();

    _records = [{id: 1, name: "Alpha"}];
}

class Place extends models.Model {
    _name = "place";
    _parent_name = "location_id";

    name = fields.Char();
    location_id = fields.Many2one({relation: "place", string: "Parent Location"});
    parent_path = fields.Char();

    _records = [
        {id: 1, name: "WH", location_id: false},
        {id: 2, name: "Stock", location_id: 1},
    ];
}

defineModels({...webModels, Category, Partner, Place});

const TREE_ARCH = `
    <list js_class="list_tree">
        <field name="name"/>
        <field name="amount" sum="Total"/>
    </list>`;
const LIST_ARCH = `
    <list>
        <field name="name"/>
        <field name="amount" sum="Total"/>
    </list>`;
const SEARCH_ARCH = `
    <search>
        <field name="name"/>
        <filter name="groupby_parent" string="Parent" context="{'group_by': 'parent_id'}"/>
    </search>`;

// The first cell also holds the arrow and the count of children: keep the name only.
const names = () => queryAllTexts(".o_data_row .o_data_cell[name='name']").map((text) => text.split("\n").pop().trim());

async function toggle(name) {
    await click(`.o_data_row:has(.o_data_cell[name='name']:contains('${name}')) .o_list_tree_toggle`);
    await animationFrame();
}

describe.current.tags("desktop");

beforeEach(() => {
    window.localStorage.clear();
});

test("CA1: the tree shows the top level, with the count of children", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    expect(names()).toEqual(["All", "Internal"]);
    expect(".o_data_row:first .o_list_tree_toggle").toHaveCount(1);
    expect(".o_data_row:first .o_list_tree_count").toHaveText("2");
});

test("CA2: opening a node shows its children, indented", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    await toggle("All");
    expect(names()).toEqual(["All", "Saleable", "Expenses", "Internal"]);
    expect(".o_data_row:nth-child(2)").toHaveClass("o_list_tree_depth_1");
    await toggle("Saleable");
    expect(names()).toEqual(["All", "Saleable", "Office", "Expenses", "Internal"]);
    expect(".o_data_row:nth-child(3)").toHaveClass("o_list_tree_depth_2");
});

test("CA3: closing a node closes its open descendants too", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    await toggle("All");
    await toggle("Saleable");
    await toggle("All");
    expect(names()).toEqual(["All", "Internal"]);
    await toggle("All");
    expect(names()).toEqual(["All", "Saleable", "Expenses", "Internal"]);
});

test("CA4: a leaf has no arrow and a click on the row opens the record", async () => {
    await mountView({
        type: "list",
        resModel: "category",
        arch: TREE_ARCH,
        selectRecord: (resId) => expect.step(`open ${resId}`),
    });
    const leaf = ".o_data_row:has(.o_data_cell[name='name']:contains('Internal'))";
    expect(`${leaf} .o_list_tree_toggle`).toHaveCount(0);
    expect(`${leaf} .o_list_tree_leaf`).toHaveCount(1);
    await click(`${leaf} .o_data_cell[name='name']`);
    await animationFrame();
    expect.verifySteps(["open 5"]);
});

test("CA5: a node shows the total of its whole subtree, the footer the visible rows", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    expect(".o_data_row:first .o_data_cell[name='amount'] .o_list_tree_subtotal").toHaveText("1,111.00");
    expect(".o_data_row:last .o_list_tree_subtotal").toHaveCount(0);
    expect(".o_data_row:last .o_data_cell[name='amount']").toHaveText("5.00");
    expect("tfoot .o_list_number").toHaveText("6.00");
});

test("CA6: sorting orders the siblings inside each branch", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    await toggle("All");
    await click("th[data-name='name']");
    await animationFrame();
    expect(names()).toEqual(["All", "Expenses", "Saleable", "Internal"]);
    await click("th[data-name='name']");
    await animationFrame();
    expect(names()).toEqual(["Internal", "All", "Saleable", "Expenses"]);
});

test("CA7: grouping shows the standard grouped list, ungrouping brings the tree back", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH, searchViewArch: SEARCH_ARCH});
    await toggle("All");
    await toggleSearchBarMenu();
    await toggleMenuItem("Parent");
    expect(".o_group_header").not.toHaveCount(0);
    expect(".o_list_tree_toggle").toHaveCount(0);
    await toggleMenuItem("Parent");
    expect(names()).toEqual(["All", "Saleable", "Expenses", "Internal"]);
});

test("CA8: a search shows the matches inside their branches, ancestors muted", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH, searchViewArch: SEARCH_ARCH});
    await editSearch("Office");
    await validateSearch();
    expect(names()).toEqual(["All", "Saleable", "Office"]);
    expect(".o_list_tree_muted").toHaveCount(2);
    expect(".o_data_row:last").not.toHaveClass("o_list_tree_muted");
});

test("CA9: selecting rows works as in a normal list", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    await toggle("All");
    await click(".o_data_row:nth-child(2) .o_list_record_selector input");
    await animationFrame();
    expect(".o_data_row.o_data_row_selected").toHaveCount(1);
    expect(".o_selection_box").toHaveCount(1);
});

test("CA10: the switch shows on a hierarchical model and toggles the tree", async () => {
    await mountView({type: "list", resModel: "category", arch: LIST_ARCH});
    expect(".o_list_tree_switch").toHaveCount(1);
    expect(names()).toEqual(["All", "Saleable", "Office", "Expenses", "Internal"]);
    await click(".o_list_tree_switch_tree");
    await animationFrame();
    expect(names()).toEqual(["All", "Internal"]);
    await click(".o_list_tree_switch");
    await animationFrame();
    expect(names()).toEqual(["All", "Saleable", "Office", "Expenses", "Internal"]);
});

test("CA10: no switch on a model without a parent field", async () => {
    await mountView({type: "list", resModel: "partner", arch: `<list><field name="name"/></list>`});
    expect(".o_list_tree_switch").toHaveCount(0);
    expect(".o_data_row").toHaveCount(1);
});

test("CA10: on a model with parent_path, its only parent many2one is used", async () => {
    await mountView({type: "list", resModel: "place", arch: `<list><field name="name"/></list>`});
    expect(".o_list_tree_switch").toHaveCount(1);
    await click(".o_list_tree_switch_tree");
    await animationFrame();
    expect(names()).toEqual(["WH"]);
    expect(".o_data_row:first .o_list_tree_count").toHaveText("1");
});

test("CA11: counts and totals only include the records the list may read", async () => {
    // The action domain stands for a record rule: Expenses is out of reach.
    await mountView({
        type: "list",
        resModel: "category",
        arch: TREE_ARCH,
        domain: [["amount", "<", 1000]],
    });
    expect(".o_data_row:first .o_list_tree_count").toHaveText("1");
    expect(".o_data_row:first .o_list_tree_subtotal").toHaveText("111.00");
});

test("CA12: a list_tree view opens as a tree", async () => {
    await mountView({type: "list", resModel: "category", arch: TREE_ARCH});
    expect(".o_list_tree_switch_tree").toHaveClass("active");
    expect(".o_data_row").toHaveCount(2);
});
