/** @odoo-module **/
import {beforeEach, describe, expect, test} from "@odoo/hoot";
import {click, queryAll, queryAllTexts, queryOne, scroll} from "@odoo/hoot-dom";
import {animationFrame, runAllTimers} from "@odoo/hoot-mock";
import {
    contains,
    defineModels,
    fields,
    models,
    mountView,
    onRpc,
    toggleMenuItem,
    toggleSearchBarMenu,
    webModels,
} from "@web/../tests/web_test_helpers";
import {computeChunkOffset, computeGridRange} from "@deltatech_widget_grid_table/grid_table/grid_table_renderer.esm";
import "@deltatech_widget_grid_table/grid_table/grid_table_view.esm";

const COUNT = 1000;

/** Preferences saved by the mock server, by view key. */
let savedPreferences = {};

class Line extends models.Model {
    _name = "line";

    name = fields.Char();
    code = fields.Char();
    color = fields.Char();
    amount = fields.Float({aggregator: "sum"});

    _records = Array.from({length: COUNT}, (_, i) => ({
        id: i + 1,
        name: `Line ${String(i + 1).padStart(4, "0")}`,
        code: `C${i + 1}`,
        color: i % 2 ? "red" : "blue",
        amount: i + 1,
    }));
}

class GridTablePreference extends models.Model {
    _name = "deltatech.grid.table.preference";

    get_grid_preference(viewKey) {
        return savedPreferences[viewKey] || false;
    }

    set_grid_preference(viewKey, values) {
        const pref = {grid_enabled: false, frozen_columns: 0, ...savedPreferences[viewKey], ...values};
        savedPreferences[viewKey] = pref;
        return pref;
    }
}

defineModels({...webModels, Line, GridTablePreference});

const GRID_ARCH = `
    <list js_class="grid_table">
        <field name="name"/>
        <field name="code"/>
        <field name="color"/>
        <field name="amount" sum="Total"/>
    </list>`;
const LIST_ARCH = GRID_ARCH.replace(` js_class="grid_table"`, "");
const EDITABLE_ARCH = GRID_ARCH.replace(`js_class="grid_table"`, `js_class="grid_table" editable="bottom"`);
const SEARCH_ARCH = `
    <search>
        <filter name="groupby_color" string="Color" context="{'group_by': 'color'}"/>
    </search>`;

const names = () => queryAllTexts(".o_data_row .o_data_cell[name='name']");

/** Lets the throttled scroll handler, the chunk timer and the chunk load run. */
async function settle() {
    for (let i = 0; i < 4; i++) {
        await animationFrame();
        await runAllTimers();
    }
    await animationFrame();
}

/** Gives the list a fixed height, as in the web client, and draws it again. */
async function fixHeight(height = 400) {
    queryOne(".o_list_renderer").style.height = `${height}px`;
    queryOne(".o_list_renderer").style.overflow = "auto";
    await scroll(".o_list_renderer", {top: 1});
    await settle();
}

async function scrollTo(top) {
    await scroll(".o_list_renderer", {top});
    await settle();
}

function rowHeight() {
    return queryAll(".o_data_row")[0].getBoundingClientRect().height;
}

/** Name of the first data row below the sticky header. */
function firstVisibleName() {
    const renderer = queryOne(".o_list_renderer");
    const headerBottom = queryOne(".o_list_renderer thead").getBoundingClientRect().bottom;
    const row = queryAll(".o_data_row").find((tr) => tr.getBoundingClientRect().top >= headerBottom - 1);
    return renderer && row?.querySelector(".o_data_cell[name='name']").textContent;
}

describe.current.tags("desktop");

beforeEach(() => {
    savedPreferences = {};
});

test("row range and chunk offset computation", () => {
    expect(computeGridRange(0, 30, 0, 300)).toEqual({first: 0, last: -1});
    // 10 visible rows, one screen of buffer below
    expect(computeGridRange(1000, 30, 0, 300)).toEqual({first: 0, last: 20});
    // In the middle: one screen above and below
    expect(computeGridRange(1000, 30, 15000, 300)).toEqual({first: 490, last: 520});
    // At the end: clamped to the last row
    expect(computeGridRange(1000, 30, 29700, 300).last).toBe(999);
    expect(computeChunkOffset(490, 520, 1000, 200)).toBe(405);
    expect(computeChunkOffset(0, 20, 1000, 200)).toBe(0);
    expect(computeChunkOffset(980, 999, 1000, 200)).toBe(800);
});

test("CA1: grid mode shows the exact count, no pager navigation and a bounded number of rows", async () => {
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH});
    await fixHeight();
    expect(".o_grid_table_switch").toHaveClass("active");
    expect(".o_pager_limit").toHaveText(String(COUNT));
    expect(".o_pager_limit_fetch").toHaveCount(0);
    expect(".o_pager_previous").toHaveAttribute("disabled");
    expect(".o_pager_next").toHaveAttribute("disabled");
    expect(".o_grid_table_spacer").toHaveCount(2);
    expect(queryAll(".o_data_row").length).toBeLessThan(151);
    expect(queryAll(".o_data_row").length).toBeGreaterThan(5);
    // The table is as high as the whole list.
    const renderer = queryOne(".o_list_renderer");
    expect(renderer.scrollHeight).toBeGreaterThan(COUNT * rowHeight() - 1);
});

test("CA2: scrolling to the middle and to the end shows the records of that position, read in chunks", async () => {
    const calls = [];
    onRpc("web_search_read", ({kwargs}) => {
        calls.push({offset: kwargs.offset, limit: kwargs.limit});
    });
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH});
    await fixHeight();
    const height = rowHeight();
    await scrollTo(500 * height);
    expect(firstVisibleName()).toBe("Line 0501");
    expect(".o_grid_table_placeholder").toHaveCount(0);
    await scrollTo(COUNT * height + 1000);
    expect(names().at(-1)).toBe("Line 1000");
    expect(calls.length).toBeGreaterThan(1);
    expect(calls.every((call) => call.limit <= 200)).toBe(true);
    expect(calls.some((call) => call.offset >= 800)).toBe(true);
});

test("CA3: the footer shows the total of the whole search, or of the selection", async () => {
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH});
    await fixHeight();
    // 1 + 2 + ... + 1000
    expect("tfoot .o_list_number").toHaveText("500,500.00");
    await click(".o_data_row:eq(0) .o_list_record_selector input");
    await click(".o_data_row:eq(1) .o_list_record_selector input");
    await animationFrame();
    expect("tfoot .o_list_number").toHaveText("3.00");
});

test("CA4: the selection survives the chunk changes and goes to the actions", async () => {
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH, actionMenus: {}});
    await fixHeight();
    await click(".o_data_row:eq(0) .o_list_record_selector input");
    await click(".o_data_row:eq(2) .o_list_record_selector input");
    await animationFrame();
    expect(".o_selection_box").toHaveText(/2\s*selected/);
    await scrollTo(COUNT * rowHeight());
    expect(names()).not.toInclude("Line 0001");
    expect(".o_selection_box").toHaveText(/2\s*selected/);
    // The footer shows the total of the selected records, also when they are not loaded
    expect("tfoot .o_list_number").toHaveText("4.00");
    await scrollTo(0);
    expect(".o_data_row.o_data_row_selected").toHaveCount(2);
    expect(queryAllTexts(".o_data_row.o_data_row_selected .o_data_cell[name='name']")).toEqual([
        "Line 0001",
        "Line 0003",
    ]);
    // Clearing the selection also clears the records out of the chunk (Odoo 19: the header
    // checkbox first selects the whole chunk, the second click clears everything)
    await click("thead .o_list_record_selector input");
    await animationFrame();
    await click("thead .o_list_record_selector input");
    await animationFrame();
    expect(".o_data_row.o_data_row_selected").toHaveCount(0);
    expect(".o_selection_box").toHaveCount(0);
});

test("CA4: the actions on the selection receive the records of other chunks", async () => {
    onRpc("unlink", ({args}) => {
        expect.step(`unlink ${[...args[0]].sort((a, b) => a - b).join(",")}`);
    });
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH, actionMenus: {}});
    await fixHeight();
    await click(".o_data_row:eq(0) .o_list_record_selector input");
    await animationFrame();
    await scrollTo(COUNT * rowHeight());
    await click(".o_data_row:last .o_list_record_selector input");
    await animationFrame();
    expect(".o_selection_box").toHaveText(/2\s*selected/);
    await contains(".o_cp_action_menus .dropdown-toggle").click();
    await toggleMenuItem("Delete");
    await contains(".modal-footer .btn-primary").click();
    await settle();
    expect.verifySteps(["unlink 1,1000"]);
});

test("CA5: an edited row is saved before the chunk moves", async () => {
    onRpc("web_save", ({args}) => {
        expect.step(`save ${args[0]} ${args[1].name}`);
    });
    await mountView({type: "list", resModel: "line", arch: EDITABLE_ARCH});
    await fixHeight();
    await click(".o_data_row:eq(0) .o_data_cell[name='name']");
    await animationFrame();
    await contains(".o_selected_row .o_data_cell[name='name'] input").edit("Edited", {confirm: "blur"});
    await scrollTo(COUNT * rowHeight());
    expect.verifySteps(["save 1 Edited"]);
    expect(names().at(-1)).toBe("Line 1000");
    await scrollTo(0);
    expect(names()[0]).toBe("Edited");
});

test("CA5: a new inline record is added at the top of the list", async () => {
    await mountView({type: "list", resModel: "line", arch: EDITABLE_ARCH});
    await fixHeight();
    await scrollTo(COUNT * rowHeight());
    await contains(".o_list_button_add").click();
    await settle();
    expect(".o_selected_row").toHaveCount(1);
    expect(queryOne(".o_list_renderer").scrollTop).toBeLessThan(2);
    expect(".o_data_row:first").toHaveClass("o_selected_row");
});

test("CA6 + CA7: frozen columns are pinned and saved for the view", async () => {
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH});
    await fixHeight();
    expect(".o_list_table").not.toHaveClass("o_grid_table_frozen");
    await contains(".o_grid_table_frozen_toggle").click();
    await contains(".o_grid_table_frozen_choice[data-count='2']").click();
    await animationFrame();
    // The selector column + 2 columns
    expect(".o_list_table").toHaveClass("o_grid_table_frozen o_grid_table_frozen_3");
    expect(".o_grid_table_frozen_count").toHaveText("2");
    const [pref] = Object.values(savedPreferences);
    expect(pref.frozen_columns).toBe(2);
    expect(Object.keys(savedPreferences)[0]).toMatch(/^line,/);
    await contains(".o_grid_table_frozen_toggle").click();
    await contains(".o_grid_table_frozen_choice[data-count='0']").click();
    await animationFrame();
    expect(".o_list_table").not.toHaveClass("o_grid_table_frozen");
});

test("CA7: the saved preference of the view is applied when the list opens", async () => {
    onRpc("get_grid_preference", ({args}) => {
        expect.step("get");
        savedPreferences[args[0]] = {grid_enabled: true, frozen_columns: 1};
    });
    await mountView({type: "list", resModel: "line", arch: LIST_ARCH});
    await fixHeight();
    expect.verifySteps(["get"]);
    expect(".o_grid_table_switch").toHaveClass("active");
    expect(".o_grid_table_spacer").toHaveCount(2);
    expect(".o_list_table").toHaveClass("o_grid_table_frozen_2");
});

test("CA7 + CA10: the grid button turns the mode on and off and saves the choice", async () => {
    const countLimits = [];
    onRpc("web_search_read", ({kwargs}) => {
        countLimits.push(kwargs.count_limit);
    });
    await mountView({type: "list", resModel: "line", arch: LIST_ARCH});
    await fixHeight();
    // Off by default on a plain list: standard pager and 80 rows
    expect(".o_grid_table_switch").not.toHaveClass("active");
    expect(".o_grid_table_spacer").toHaveCount(0);
    expect(".o_pager_value").toHaveText("1-80");
    expect(".o_data_row").toHaveCount(80);
    await contains(".o_grid_table_switch").click();
    await settle();
    expect(".o_grid_table_switch").toHaveClass("active");
    expect(".o_grid_table_spacer").toHaveCount(2);
    expect(Object.values(savedPreferences)[0].grid_enabled).toBe(true);
    await contains(".o_grid_table_switch").click();
    await settle();
    expect(".o_grid_table_spacer").toHaveCount(0);
    expect(".o_pager_value").toHaveText("1-80");
    expect(Object.values(savedPreferences)[0].grid_enabled).toBe(false);
    // Off again: the count is limited as in the standard list, not exact as in grid mode
    expect(countLimits.at(-1)).toBe(countLimits[0]);
    expect(countLimits[0]).toBeLessThan(Number.MAX_SAFE_INTEGER);
    // Then the list is the standard one: changing the page keeps the page size of 80
    await contains(".o_pager_next").click();
    expect(".o_pager_value").toHaveText("81-160");
    expect(countLimits.at(-1)).toBe(countLimits[0]);
});

test("CA8: a view with js_class grid_table starts in grid mode", async () => {
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH});
    expect(".o_grid_table_switch").toHaveClass("active");
    expect(".o_pager_value").toHaveText(`1-${COUNT}`);
});

test("CA9: a grouped list is the standard grouped list, with frozen columns", async () => {
    savedPreferences = {};
    await mountView({type: "list", resModel: "line", arch: GRID_ARCH, searchViewArch: SEARCH_ARCH});
    await contains(".o_grid_table_frozen_toggle").click();
    await contains(".o_grid_table_frozen_choice[data-count='1']").click();
    await toggleSearchBarMenu();
    await toggleMenuItem("Color");
    await animationFrame();
    expect(".o_group_header").toHaveCount(2);
    expect(".o_grid_table_spacer").toHaveCount(0);
    expect(".o_list_table").toHaveClass("o_grid_table_frozen");
    await toggleMenuItem("Color");
    await settle();
    expect(".o_group_header").toHaveCount(0);
    expect(".o_grid_table_spacer").toHaveCount(2);
});
