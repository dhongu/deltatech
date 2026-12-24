/** @odoo-module **/
import {describe, expect, test} from "@odoo/hoot";
import {
    click,
    hover,
    manuallyDispatchProgrammaticEvent,
    queryAll,
    queryAllTexts,
    queryFirst,
    rightClick,
} from "@odoo/hoot-dom";
import {animationFrame} from "@odoo/hoot-mock";
import {
    contains,
    defineModels,
    fields,
    getFacetTexts,
    models,
    mockService,
    mountView,
    onRpc,
    patchWithCleanup,
    webModels,
} from "@web/../tests/web_test_helpers";
import "@deltatech_widget_context_menu/context_menu/list_renderer.esm";
import "@deltatech_widget_context_menu/context_menu/list_controller.esm";

class Partner extends models.Model {
    _name = "partner";

    name = fields.Char();

    _records = [
        {id: 1, name: "Azure Interior"},
        {id: 2, name: "Deco Addict"},
    ];
}

class Line extends models.Model {
    _name = "line";

    name = fields.Char();
    partner_id = fields.Many2one({relation: "partner", string: "Supplier"});
    order_id = fields.Many2one({relation: "order"});

    _records = [{id: 1, name: "Desk", partner_id: 2, order_id: 1}];

    _views = {
        form: `<form><field name="name"/></form>`,
    };
}

class Tag extends models.Model {
    _name = "tag";

    name = fields.Char();
    active = fields.Boolean({default: true});

    _records = [
        {id: 1, name: "VIP", active: true},
        {id: 2, name: "Retail", active: true},
        {id: 3, name: "Old", active: false},
    ];

    _views = {
        search: `<search><field name="name"/></search>`,
    };
}

class Order extends models.Model {
    _name = "order";

    name = fields.Char({string: "Reference"});
    partner_id = fields.Many2one({relation: "partner", string: "Customer"});
    user_id = fields.Many2one({relation: "partner", string: "Salesperson"});
    state = fields.Selection({
        string: "Status",
        selection: [
            ["draft", "Quotation"],
            ["sale", "Sales Order"],
        ],
    });
    date = fields.Date({string: "Order Date"});
    amount = fields.Float({string: "Amount"});
    note = fields.Char({string: "Note", groupable: false});
    line_ids = fields.One2many({relation: "line", relation_field: "order_id", string: "Lines"});

    _records = [
        {
            id: 1,
            name: "S001",
            partner_id: 1,
            user_id: 2,
            state: "sale",
            date: "2026-12-01",
            amount: 10,
            note: "a",
            line_ids: [1],
        },
        {id: 2, name: "S002", partner_id: 1, user_id: false, state: "draft", date: "2026-12-02", amount: 20},
        {id: 3, name: "S003", partner_id: 2, user_id: 2, state: "sale", date: "2026-12-01", amount: 30},
    ];

    _views = {
        form: `<form><field name="name"/></form>`,
        search: `<search><field name="name"/></search>`,
    };
}

defineModels({...webModels, Partner, Line, Tag, Order});

const LIST_ARCH = `
    <list>
        <field name="name"/>
        <field name="partner_id"/>
        <field name="user_id"/>
        <field name="state"/>
        <field name="date"/>
        <field name="amount"/>
        <field name="note"/>
    </list>`;

const cell = (row, name) => queryAll(`.o_data_row:nth-child(${row}) .o_data_cell[name='${name}']`)[0];
const menuItems = () => queryAll(".o_list_context_menu_item").map((el) => el.dataset.item);
const references = () => queryAllTexts(".o_data_row .o_data_cell[name='name']");

async function openMenu(row, name) {
    await rightClick(cell(row, name));
    await animationFrame();
}

async function choose(item) {
    await click(`.o_list_context_menu_item[data-item='${item}']`);
    await animationFrame();
}

describe.current.tags("desktop");

test("CA1: a right-click on a cell opens the menu at the cursor", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    expect(".o_list_context_menu").toHaveCount(1);
    expect(menuItems()).toEqual([
        "filter",
        "exclude",
        "group_by",
        "copy_value",
        "open_related",
        "copy_name",
        "copy_id",
        "open",
        "open_new_tab",
        "duplicate",
        "delete",
    ]);
    expect(queryFirst(".o_list_context_menu_item[data-item='filter']")).toHaveText("Filter on “Azure Interior”");
});

test("CA1: a click elsewhere closes the menu without action", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    await click(document.body);
    await animationFrame();
    expect(".o_list_context_menu").toHaveCount(0);
    expect(references()).toEqual(["S001", "S002", "S003"]);
});

test("CA2: filter on the clicked many2one value", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    await choose("filter");
    expect(getFacetTexts()).toEqual(["Customer = Azure Interior"]);
    expect(references()).toEqual(["S001", "S002"]);
});

test("CA2: the same filter twice gives a single facet", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    await choose("filter");
    await openMenu(1, "partner_id");
    await choose("filter");
    expect(getFacetTexts()).toEqual(["Customer = Azure Interior"]);
});

test("CA3: exclude the clicked value", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    await choose("exclude");
    expect(getFacetTexts()).toEqual(["Customer ≠ Azure Interior"]);
    expect(references()).toEqual(["S003"]);
});

test("CA4: a selection is filtered with its displayed label", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "state");
    await choose("filter");
    expect(getFacetTexts()).toEqual(["Status = Sales Order"]);
    expect(references()).toEqual(["S001", "S003"]);
});

test("CA5: an empty cell filters on the field not being set", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(2, "user_id");
    expect(queryFirst(".o_list_context_menu_item[data-item='filter']")).toHaveText("Filter on “not set”");
    await choose("filter");
    expect(getFacetTexts()).toEqual(["Salesperson is not set"]);
    expect(references()).toEqual(["S002"]);
});

test("CA6: a date is filtered on the same day", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "date");
    await choose("filter");
    expect(getFacetTexts()).toEqual(["Order Date = 12/01/2026"]);
    expect(references()).toEqual(["S001", "S003"]);
});

test("CA7: group by the clicked column", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    await choose("group_by");
    expect(getFacetTexts()).toEqual(["Customer"]);
    expect(".o_group_header").toHaveCount(2);
});

test("CA7: no group-by entry for a column that cannot be grouped", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "note");
    expect(menuItems()).not.toInclude("group_by");
    expect(menuItems()).toInclude("filter");
});

test("CA8: copy the displayed value", async () => {
    patchWithCleanup(navigator.clipboard, {
        async writeText(text) {
            expect.step(text);
        },
    });
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(3, "amount");
    await choose("copy_value");
    expect.verifySteps(["30.00"]);
    expect(".o_notification").toHaveText("Copied to the clipboard");
});

test("CA9: open and copy the related record of a many2one", async () => {
    patchWithCleanup(navigator.clipboard, {
        async writeText(text) {
            expect.step(`copy ${text}`);
        },
    });
    mockService("action", {
        doAction(action) {
            expect.step(`${action.res_model} ${action.res_id}`);
        },
    });
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    await openMenu(1, "partner_id");
    await choose("open_related");
    await openMenu(1, "partner_id");
    await choose("copy_name");
    await openMenu(1, "partner_id");
    await choose("copy_id");
    expect.verifySteps(["partner 1", "copy Azure Interior", "copy 1"]);
});

test("CA10: open the row, in place or in a new tab", async () => {
    await mountView({
        type: "list",
        resModel: "order",
        arch: LIST_ARCH,
        selectRecord(resId, options) {
            expect.step(`${resId} ${Boolean(options.newWindow)}`);
        },
    });
    await openMenu(2, "name");
    await choose("open");
    await openMenu(2, "name");
    await choose("open_new_tab");
    expect.verifySteps(["2 false", "2 true"]);
});

test("CA11: Shift, Ctrl or Cmd + right-click keep the browser menu", async () => {
    await mountView({type: "list", resModel: "order", arch: LIST_ARCH});
    for (const modifier of ["shiftKey", "ctrlKey", "metaKey"]) {
        const [event] = await manuallyDispatchProgrammaticEvent(cell(1, "partner_id"), "contextmenu", {
            bubbles: true,
            cancelable: true,
            [modifier]: true,
        });
        await animationFrame();
        expect(event.defaultPrevented).toBe(false);
        expect(".o_list_context_menu").toHaveCount(0);
    }
});

test("CA12: no menu in the row being edited", async () => {
    await mountView({
        type: "list",
        resModel: "order",
        arch: `<list editable="bottom"><field name="name"/><field name="partner_id"/></list>`,
    });
    await click(cell(1, "name"));
    await animationFrame();
    await rightClick(".o_selected_row .o_data_cell[name='name'] input");
    await animationFrame();
    expect(".o_list_context_menu").toHaveCount(0);
    await openMenu(1, "partner_id");
    expect(".o_list_context_menu").toHaveCount(0);
    await openMenu(2, "partner_id");
    expect(".o_list_context_menu").toHaveCount(1);
});

test("CA13: a list inside a form has no filter or group-by entries", async () => {
    await mountView({
        type: "form",
        resModel: "order",
        resId: 1,
        arch: `<form>
            <field name="name"/>
            <field name="line_ids">
                <list><field name="name"/><field name="partner_id"/></list>
            </field>
        </form>`,
    });
    await rightClick(".o_field_x2many .o_data_row .o_data_cell[name='partner_id']");
    await animationFrame();
    expect(menuItems()).toEqual(["copy_value", "open_related", "copy_name", "copy_id", "open"]);
});

test("CA13: the menu also opens on the lines of an editable one2many in edition", async () => {
    await mountView({
        type: "form",
        resModel: "order",
        resId: 1,
        arch: `<form>
            <field name="name"/>
            <field name="line_ids">
                <list editable="bottom"><field name="name"/><field name="partner_id"/></list>
            </field>
        </form>`,
    });
    await rightClick(".o_field_x2many .o_data_row .o_data_cell[name='partner_id']");
    await animationFrame();
    expect(menuItems()).toEqual(["copy_value", "open_related", "copy_name", "copy_id", "open"]);
});

test("CA1: in a column group, the menu acts on the field under the cursor", async () => {
    await mountView({
        type: "list",
        resModel: "order",
        arch: `<list>
            <field name="name"/>
            <column string="Customer and status"><field name="partner_id"/><field name="state"/></column>
        </list>`,
    });
    await rightClick(".o_data_row:nth-child(1) .o_column_group_field[data-field-name='state']");
    await animationFrame();
    expect(queryFirst(".o_list_context_menu_item[data-item='filter']")).toHaveText("Filter on “Sales Order”");
    await choose("filter");
    expect(getFacetTexts()).toEqual(["Status = Sales Order"]);
});

const TAG_ARCH = `<list><field name="name"/><field name="active" column_invisible="1"/></list>`;
const tagNames = () => queryAllTexts(".o_data_row .o_data_cell[name='name']");

test("CA15: the Actions section lists duplicate, archive, delete and the bound actions", async () => {
    await mountView({
        type: "list",
        resModel: "tag",
        arch: TAG_ARCH,
        actionMenus: {action: [{id: 99, name: "Mark as VIP"}], print: []},
    });
    await openMenu(1, "name");
    expect(menuItems()).toEqual([
        "filter",
        "exclude",
        "group_by",
        "copy_value",
        "open",
        "open_new_tab",
        "duplicate",
        "archive",
        "delete",
        "more_actions",
    ]);
    expect(queryAllTexts(".o_list_context_menu .dropdown-header")).toEqual(["Name", "Record", "Actions"]);
    expect(".o_list_context_menu_item[data-item='delete']").toHaveClass("text-danger");
    expect(".o_list_context_menu_item[data-item='delete'] .oi[data-icon='delete']").toHaveCount(1);
    expect(".o_list_context_menu_item > .oi.me-2[data-icon]").toHaveCount(10);
    expect(".o_list_context_menu_item[data-item='action_99']").toHaveCount(0);
});

test("CA15: the list's actions open in a submenu, on hover or on click", async () => {
    await mountView({
        type: "list",
        resModel: "tag",
        arch: TAG_ARCH,
        actionMenus: {
            action: [
                {id: 99, name: "Mark as VIP"},
                {id: 98, name: "Send"},
            ],
            print: [],
        },
    });
    await openMenu(1, "name");
    await hover(".o_list_context_menu_item[data-item='more_actions']");
    await animationFrame();
    expect(".o_list_context_menu").toHaveCount(2);
    expect(queryAllTexts(".o_list_context_menu:last .o_list_context_menu_item")).toEqual(["Mark as VIP", "Send"]);
    await hover(".o_list_context_menu_item[data-item='duplicate']");
    await animationFrame();
    expect(".o_list_context_menu").toHaveCount(1);
    await choose("more_actions");
    expect(".o_list_context_menu").toHaveCount(2);
    await choose("more_actions");
    expect(".o_list_context_menu").toHaveCount(2);
});

test("CA16: duplicate copies only the clicked row", async () => {
    onRpc("copy", ({args}) => {
        expect.step(`copy ${JSON.stringify(args[0])}`);
    });
    await mountView({type: "list", resModel: "tag", arch: TAG_ARCH});
    await click(".o_data_row:nth-child(1) .o_list_record_selector input");
    await animationFrame();
    await openMenu(2, "name");
    await choose("duplicate");
    expect.verifySteps(["copy [2]"]);
    expect(tagNames()).toEqual(["VIP", "Retail", "Retail"]);
});

test("CA17: archive asks for confirmation and the row leaves the list", async () => {
    onRpc("action_archive", ({args}) => {
        expect.step(`archive ${JSON.stringify(args[0])}`);
    });
    await mountView({type: "list", resModel: "tag", arch: TAG_ARCH});
    await openMenu(2, "name");
    await choose("archive");
    expect(".modal").toHaveCount(1);
    await contains(".modal-footer .btn-primary").click();
    expect.verifySteps(["archive [2]"]);
    expect(tagNames()).toEqual(["VIP"]);
});

test("CA17: unarchive restores an archived row without a dialog", async () => {
    onRpc("action_unarchive", ({args}) => {
        expect.step(`unarchive ${JSON.stringify(args[0])}`);
    });
    await mountView({type: "list", resModel: "tag", arch: TAG_ARCH, context: {active_test: false}});
    await openMenu(3, "name");
    expect(menuItems()).toInclude("unarchive");
    await choose("unarchive");
    expect(".modal").toHaveCount(0);
    expect.verifySteps(["unarchive [3]"]);
});

test("CA18: delete asks for confirmation and removes only the clicked row", async () => {
    onRpc("web_unlink", ({args}) => {
        expect.step(`unlink ${JSON.stringify(args[0])}`);
    });
    await mountView({type: "list", resModel: "tag", arch: TAG_ARCH});
    await click(".o_data_row:nth-child(1) .o_list_record_selector input");
    await animationFrame();
    await openMenu(2, "name");
    await choose("delete");
    expect(".modal").toHaveCount(1);
    await contains(".modal-footer .btn-danger").click();
    expect.verifySteps(["unlink [2]"]);
    expect(tagNames()).toEqual(["VIP"]);
});

test("CA19: a bound action runs on the clicked record only", async () => {
    mockService("action", {
        doAction(action, options) {
            const {active_id: activeId, active_ids: activeIds, active_model: activeModel} = options.additionalContext;
            expect.step(`${action} ${activeModel} ${activeId} ${JSON.stringify(activeIds)}`);
        },
    });
    await mountView({
        type: "list",
        resModel: "tag",
        arch: TAG_ARCH,
        actionMenus: {action: [{id: 99, name: "Mark as VIP"}], print: []},
    });
    await click(".o_data_row:nth-child(1) .o_list_record_selector input");
    await animationFrame();
    await openMenu(2, "name");
    await choose("more_actions");
    await choose("action_99");
    expect(".o_list_context_menu").toHaveCount(0);
    expect.verifySteps(["99 tag 2 [2]"]);
});

test("CA20: entries the view does not allow are not shown", async () => {
    await mountView({
        type: "list",
        resModel: "order",
        arch: `<list duplicate="0" delete="0"><field name="name"/></list>`,
    });
    await openMenu(1, "name");
    expect(menuItems()).not.toInclude("duplicate");
    expect(menuItems()).not.toInclude("delete");
    expect(menuItems()).not.toInclude("archive");
    expect(".o_list_context_menu .dropdown-header:contains(Actions)").toHaveCount(0);
});
