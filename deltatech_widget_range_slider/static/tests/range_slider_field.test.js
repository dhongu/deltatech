import {describe, expect, test} from "@odoo/hoot";
import {drag, edit, pointerDown, pointerUp, press, queryAllTexts, queryOne} from "@odoo/hoot-dom";
import {animationFrame} from "@odoo/hoot-mock";
import {
    clickSave,
    contains,
    defineModels,
    fields,
    models,
    mountView,
    onRpc,
    webModels,
} from "@web/../tests/web_test_helpers";

class Line extends models.Model {
    _name = "range.line";
    name = fields.Char();
    qty_from = fields.Integer({string: "From"});
    qty_to = fields.Integer({string: "To"});
    temp_min = fields.Float({string: "Min temperature", digits: [16, 1]});
    temp_max = fields.Float({string: "Max temperature", digits: [16, 1]});
    lim_min = fields.Float({string: "Lower limit"});
    lim_max = fields.Float({string: "Upper limit"});
    qty_cap = fields.Integer({string: "Cap", readonly: true});
    _records = [
        {
            id: 1,
            name: "Line 1",
            qty_from: 20,
            qty_to: 60,
            temp_min: 10,
            temp_max: 25,
            lim_min: 0,
            lim_max: 50,
            qty_cap: 60,
        },
        {
            id: 2,
            name: "Line 2",
            qty_from: 5,
            qty_to: false,
            temp_min: false,
            temp_max: false,
            lim_min: false,
            lim_max: false,
        },
        {
            id: 3,
            name: "Line 3",
            qty_from: 30,
            qty_to: 10,
            temp_min: false,
            temp_max: false,
            lim_min: false,
            lim_max: false,
        },
    ];
}

const {ResCompany, ResPartner, ResUsers} = webModels;

defineModels([Line, ResCompany, ResPartner, ResUsers]);

const QTY = ".o_field_widget[name=qty_from]";
const TEMP = ".o_field_widget[name=temp_min]";
const START = (field = QTY) => `${field} .o_range_slider_handle[data-handle=start]`;
const END = (field = QTY) => `${field} .o_range_slider_handle[data-handle=end]`;
const TEXT = (field = QTY) => `${field} .o_range_slider_text`;
const RANGE = `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to'}"/>`;

async function mountForm(fieldNode, {extra = "", resId = 1} = {}) {
    await mountView({
        type: "form",
        resModel: "range.line",
        resId,
        arch: `<form><sheet><group>${fieldNode}${extra}</group></sheet></form>`,
    });
}

function track(selector) {
    return queryOne(selector).closest(".o_range_slider_track");
}

/** Drags a handle to `ratio` (0..1) of its track's width, then releases it. */
async function dragTo(handleSelector, ratio) {
    const trackEl = track(handleSelector);
    const width = trackEl.getBoundingClientRect().width;
    const {moveTo, drop} = await drag(handleSelector);
    await moveTo(trackEl, {position: {x: width * ratio, y: 1}, relative: true});
    await drop(trackEl, {position: {x: width * ratio, y: 1}, relative: true});
    await animationFrame();
}

/** Clicks / taps the track of `field` at `ratio` (0..1) of its width. */
async function clickTrack(field, ratio) {
    const trackEl = queryOne(`${field} .o_range_slider_track`);
    const options = {position: {x: trackEl.getBoundingClientRect().width * ratio, y: 1}, relative: true};
    await pointerDown(trackEl, options);
    await pointerUp(trackEl, options);
    await animationFrame();
}

async function pressOn(handleSelector, key) {
    queryOne(handleSelector).focus();
    await press(key);
    await animationFrame();
}

function expectSaved(...steps) {
    expect.verifySteps(steps);
}

function watchSave(fieldNames) {
    onRpc("range.line", "web_save", ({args}) => {
        const values = fieldNames.map((f) => `${f}=${args[1][f]}`).join(" ");
        expect.step(`save ${values}`);
    });
}

describe("RangeSlider (desktop)", () => {
    test.tags("desktop");
    test("CA1: a track with two handles at the values, and the interval as text", async () => {
        await mountForm(RANGE);
        expect(`${QTY} .o_range_slider_track`).toHaveCount(1);
        expect(`${QTY} [role=slider]`).toHaveCount(2);
        expect(START()).toHaveAttribute("style", "left: 20%;");
        expect(END()).toHaveAttribute("style", "left: 60%;");
        expect(START()).toHaveAttribute("aria-valuenow", "20");
        expect(END()).toHaveAttribute("aria-valuenow", "60");
        expect(TEXT()).toHaveText("20 – 60");
    });

    test.tags("desktop");
    test("CA2: read mode shows only the interval as text", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" readonly="1" options="{'end_field': 'qty_to'}"/>`
        );
        expect(`${QTY} .o_range_slider_track`).toHaveCount(0);
        expect(`${QTY} .o_range_slider_readonly`).toHaveText("20 – 60");
    });

    test.tags("desktop");
    test("CA3: dragging the 'from' handle writes the value on release", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE);
        await dragTo(START(), 0.3);
        expect(TEXT()).toHaveText("30 – 60");
        await clickSave();
        expectSaved("save qty_from=30 qty_to=undefined");
    });

    test.tags("desktop");
    test("CA4: a click on the track moves the nearer handle", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE);
        await clickTrack(QTY, 0.9);
        expect(TEXT()).toHaveText("20 – 90");
        await clickTrack(QTY, 0.1);
        expect(TEXT()).toHaveText("10 – 90");
        await clickSave();
        expectSaved("save qty_from=10 qty_to=90");
    });

    test.tags("desktop");
    test("CA5: arrows, PageUp / PageDown, Home / End", async () => {
        await mountForm(RANGE);
        await pressOn(START(), "ArrowRight");
        expect(TEXT()).toHaveText("21 – 60");
        await pressOn(START(), "ArrowUp");
        expect(TEXT()).toHaveText("22 – 60");
        await pressOn(START(), "ArrowLeft");
        await pressOn(START(), "ArrowDown");
        expect(TEXT()).toHaveText("20 – 60");
        await pressOn(START(), "PageUp");
        expect(TEXT()).toHaveText("30 – 60");
        await pressOn(START(), "PageDown");
        expect(TEXT()).toHaveText("20 – 60");
        await pressOn(START(), "Home");
        expect(TEXT()).toHaveText("0 – 60");
        await pressOn(START(), "End");
        expect(TEXT()).toHaveText("60 – 60");
        await pressOn(END(), "End");
        expect(TEXT()).toHaveText("60 – 100");
    });

    test.tags("desktop");
    test("CA6: the handles cannot cross", async () => {
        await mountForm(RANGE);
        await dragTo(START(), 0.9);
        expect(TEXT()).toHaveText("60 – 60");
        await pressOn(START(), "ArrowRight");
        expect(TEXT()).toHaveText("60 – 60");
        await dragTo(END(), 0.05);
        expect(TEXT()).toHaveText("60 – 60");
        await pressOn(END(), "ArrowLeft");
        expect(TEXT()).toHaveText("60 – 60");
    });

    test.tags("desktop");
    test("CA7: values snap to the step, rounded to the field's decimals", async () => {
        await mountForm(
            `<field name="temp_min" widget="range_slider" options="{'end_field': 'temp_max', 'min': 0, 'max': 40, 'step': 0.5}"/>`
        );
        expect(TEXT(TEMP)).toHaveText("10.0 – 25.0");
        // 12.3 on a 0–40 track snaps to 12.5.
        await dragTo(START(TEMP), 12.3 / 40);
        expect(TEXT(TEMP)).toHaveText("12.5 – 25.0");
        await pressOn(START(TEMP), "ArrowRight");
        expect(TEXT(TEMP)).toHaveText("13.0 – 25.0");
    });

    test.tags("desktop");
    test("CA7: integer fields get whole values", async () => {
        await mountForm(RANGE);
        await dragTo(START(), 0.333);
        expect(START()).toHaveAttribute("aria-valuenow", "33");
    });

    test.tags("desktop");
    test("CA8: limits from fields follow the record", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'min_field': 'lim_min', 'max_field': 'lim_max'}"/>`,
            {extra: `<field name="lim_max"/>`}
        );
        expect(END()).toHaveAttribute("aria-valuemax", "50");
        // The value (60) is beyond the track: the handle stays at the end, the text keeps 60.
        expect(END()).toHaveAttribute("style", "left: 100%;");
        expect(TEXT()).toHaveText("20 – 60");
        await contains(".o_field_widget[name=lim_max] input").edit("80");
        expect(END()).toHaveAttribute("aria-valuemax", "80");
        expect(END()).toHaveAttribute("style", "left: 75%;");
    });

    test.tags("desktop");
    test("CA8: the stricter of a fixed limit and a field limit; empty field limit ignored", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'max': 40, 'max_field': 'lim_max'}"/>`
        );
        expect(END()).toHaveAttribute("aria-valuemax", "40");
        await pressOn(START(), "End");
        expect(TEXT()).toHaveText("40 – 60");
    });

    test.tags("desktop");
    test("CA8: limits in conflict disable the track", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'min': 50, 'max': 10}"/>`
        );
        expect(`${QTY} .o_range_slider`).toHaveClass("o_range_slider_disabled");
        expect(START()).toHaveAttribute("tabindex", "-1");
        await pressOn(START(), "ArrowRight");
        expect(TEXT()).toHaveText("20 – 60");
    });

    test.tags("desktop");
    test("CA9: without end_field, a single handle", async () => {
        watchSave(["qty_from"]);
        await mountForm(`<field name="qty_from" widget="range_slider"/>`);
        expect(`${QTY} [role=slider]`).toHaveCount(1);
        expect(TEXT()).toHaveText("20");
        await clickTrack(QTY, 0.75);
        expect(TEXT()).toHaveText("75");
        await clickSave();
        expectSaved("save qty_from=75");
    });

    test.tags("desktop");
    test("CA9: single handle in read mode", async () => {
        await mountForm(`<field name="qty_from" widget="range_slider" readonly="1"/>`);
        expect(`${QTY} .o_range_slider_readonly`).toHaveText("20");
    });

    test.tags("desktop");
    test("CA10: from > to is invalid and blocks the save", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE, {extra: `<field name="qty_to" string="To (typed)"/>`});
        await contains(".o_field_widget[name=qty_to] input").edit("10");
        expect(`${QTY} .o_range_slider_error`).toHaveText("From must not be greater than To");
        expect(`${QTY} .o_range_slider`).toHaveClass("o_range_slider_invalid");
        // Odoo disables Save while a field is invalid (on Odoo 19 the Field wrapper shows it on
        // the next render).
        await animationFrame();
        expect(QTY).toHaveClass("o_field_invalid");
        expect(".o_form_button_save").not.toBeEnabled();
        expect.verifySteps([]);
        await contains(".o_field_widget[name=qty_to] input").edit("70");
        expect(`${QTY} .o_range_slider_error`).toHaveCount(0);
        await clickSave();
        expectSaved("save qty_from=undefined qty_to=70");
    });

    test.tags("desktop");
    test("CA10: a record opened with from > to shows the message but stays clean", async () => {
        await mountForm(RANGE, {resId: 3});
        expect(`${QTY} .o_range_slider_error`).toHaveCount(1);
        expect(QTY).not.toHaveClass("o_field_invalid");
        expect(".o_form_button_save").not.toBeVisible();
    });

    test.tags("desktop");
    test("CA11: in an editable list, keys stay on the slider and the row is saved", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountView({
            type: "list",
            resModel: "range.line",
            arch: `<list editable="bottom">
                <field name="name"/>
                ${RANGE}
            </list>`,
        });
        // Not edited: the interval as text.
        expect(".o_data_row:eq(0) .o_range_slider").toHaveCount(0);
        expect(".o_data_row:eq(0) .o_data_cell:eq(1)").toHaveText("20 – 60");
        await contains(".o_data_row:eq(0) .o_data_cell:eq(1)").click();
        expect(".o_data_row:eq(0) .o_range_slider").toHaveCount(1);
        await pressOn(".o_data_row:eq(0) .o_range_slider_handle[data-handle=end]", "ArrowDown");
        await pressOn(".o_data_row:eq(0) .o_range_slider_handle[data-handle=end]", "ArrowUp");
        await pressOn(".o_data_row:eq(0) .o_range_slider_handle[data-handle=end]", "ArrowUp");
        expect(".o_data_row:eq(0)").toHaveClass("o_selected_row");
        await dragTo(".o_data_row:eq(0) .o_range_slider_handle[data-handle=start]", 0.25);
        expect(".o_data_row:eq(0) .o_range_slider_text").toHaveText("25 – 61");
        await contains(".o_list_view .o_list_button_save").click();
        expectSaved("save qty_from=25 qty_to=61");
    });

    // ------------------------------------------------------------------
    // Tooltips, scale, unit (sap.m.Slider showAdvancedTooltip, inputsAsTooltips, enableTickmarks)
    // ------------------------------------------------------------------

    const TOOLTIP = (handle, field = QTY) => `${field} .o_range_slider_tooltip[data-handle=${handle}]`;
    const TOOLTIP_INPUT = (handle, field = QTY) => `${TOOLTIP(handle, field)} input`;

    async function typeInTooltip(handle, value, key = "Enter", field = QTY) {
        queryOne(TOOLTIP_INPUT(handle, field)).focus();
        await edit(value);
        if (key) {
            await press(key);
        }
        await animationFrame();
    }

    test.tags("desktop");
    test("CA13: show_tooltip shows the value of each handle and follows a drag", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'show_tooltip': true}"/>`
        );
        expect(`${QTY} .o_range_slider`).toHaveClass("o_range_slider_has_tooltip");
        expect(TOOLTIP("start")).toHaveText("20");
        expect(TOOLTIP("end")).toHaveText("60");
        expect(TOOLTIP("start")).toHaveAttribute("style", "left: 20%;");
        expect(`${QTY} .o_range_slider_tooltip input`).toHaveCount(0);
        await pressOn(START(), "ArrowRight");
        expect(TOOLTIP("start")).toHaveText("21");
    });

    test.tags("desktop");
    test("CA13: no tooltip by default", async () => {
        await mountForm(RANGE);
        expect(`${QTY} .o_range_slider_tooltip`).toHaveCount(0);
    });

    test.tags("desktop");
    test("CA14: editable tooltip: Enter applies the typed value, snapped and kept in range", async () => {
        watchSave(["temp_min", "temp_max"]);
        await mountForm(
            `<field name="temp_min" widget="range_slider"
                    options="{'end_field': 'temp_max', 'min': 0, 'max': 40, 'step': 0.5, 'editable_tooltip': true}"/>`
        );
        expect(TOOLTIP_INPUT("start", TEMP)).toHaveValue("10.0");
        // 12.3 snaps to the step.
        await typeInTooltip("start", "12.3", "Enter", TEMP);
        expect(TEXT(TEMP)).toHaveText("12.5 – 25.0");
        expect(TOOLTIP_INPUT("start", TEMP)).toHaveValue("12.5");
        // "from" cannot pass "to".
        await typeInTooltip("start", "30", "Enter", TEMP);
        expect(TEXT(TEMP)).toHaveText("25.0 – 25.0");
        // Beyond the track: kept at its end.
        await typeInTooltip("end", "99", "Enter", TEMP);
        expect(TEXT(TEMP)).toHaveText("25.0 – 40.0");
        await clickSave();
        expectSaved("save temp_min=25 temp_max=40");
    });

    test.tags("desktop");
    test("CA14: editable tooltip: blur applies, Escape and text that is not a number revert", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'inputs_as_tooltips': true}"/>`
        );
        await typeInTooltip("end", "75", null);
        expect(TEXT()).toHaveText("20 – 60");
        queryOne(TOOLTIP_INPUT("end")).blur();
        await animationFrame();
        expect(TEXT()).toHaveText("20 – 75");
        await typeInTooltip("end", "90", "Escape");
        expect(TEXT()).toHaveText("20 – 75");
        expect(TOOLTIP_INPUT("end")).toHaveValue("75");
        expect(END()).toBeFocused();
        await typeInTooltip("end", "abc", "Enter");
        expect(TEXT()).toHaveText("20 – 75");
        expect(TOOLTIP_INPUT("end")).toHaveValue("75");
    });

    test.tags("desktop");
    test("CA14: going through the tooltip input without typing changes nothing", async () => {
        // 10 is not on the grid of a step of 3 (0, 3, 6, 9, 12, ...).
        await mountForm(
            `<field name="temp_min" widget="range_slider"
                    options="{'end_field': 'temp_max', 'step': 3, 'editable_tooltip': true}"/>`
        );
        queryOne(TOOLTIP_INPUT("start", TEMP)).focus();
        queryOne(TOOLTIP_INPUT("start", TEMP)).blur();
        await animationFrame();
        await pressOn(START(TEMP), "F2");
        await press("Escape");
        await animationFrame();
        expect(TEXT(TEMP)).toHaveText("10.0 – 25.0");
        expect(".o_form_button_save").not.toBeVisible();
    });

    test.tags("desktop");
    test("CA14: F2 on a handle moves the focus to its tooltip input", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'editable_tooltip': true}"/>`
        );
        await pressOn(START(), "F2");
        expect(TOOLTIP_INPUT("start")).toBeFocused();
    });

    test.tags("desktop");
    test("CA14: a read-only 'to' field keeps a plain tooltip", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_cap', 'editable_tooltip': true}"/>`
        );
        expect(TOOLTIP_INPUT("start")).toHaveCount(1);
        expect(TOOLTIP_INPUT("end")).toHaveCount(0);
        expect(TOOLTIP("end")).toHaveText("60");
    });

    test.tags("desktop");
    test("CA14: single handle with an editable tooltip", async () => {
        watchSave(["qty_from"]);
        await mountForm(`<field name="qty_from" widget="range_slider" options="{'editable_tooltip': true}"/>`);
        await typeInTooltip("start", "42");
        expect(TEXT()).toHaveText("42");
        await clickSave();
        expectSaved("save qty_from=42");
    });

    test.tags("desktop");
    test("CA14: the tooltip input in an editable list keeps Enter for itself", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountView({
            type: "list",
            resModel: "range.line",
            arch: `<list editable="bottom">
                <field name="name"/>
                <field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'editable_tooltip': true}"/>
            </list>`,
        });
        await contains(".o_data_row:eq(0) .o_data_cell:eq(1)").click();
        await typeInTooltip("end", "65", "Enter", ".o_data_row:eq(0) .o_field_widget[name=qty_from]");
        expect(".o_data_row:eq(0)").toHaveClass("o_selected_row");
        expect(".o_data_row:eq(0) .o_range_slider_text").toHaveText("20 – 65");
        await contains(".o_list_view .o_list_button_save").click();
        expectSaved("save qty_from=undefined qty_to=65");
    });

    test.tags("desktop");
    test("CA15: tick marks split the track evenly, labels at both ends", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'step': 10, 'tickmarks': true}"/>`
        );
        expect(`${QTY} .o_range_slider`).toHaveClass("o_range_slider_has_scale");
        // One mark per step: 0, 10, ..., 100.
        expect(`${QTY} .o_range_slider_tick`).toHaveCount(11);
        expect(`${QTY} .o_range_slider_tick:eq(5)`).toHaveAttribute("style", "left: 50%;");
        const labels = queryAllTexts(`${QTY} .o_range_slider_label`);
        expect(labels[0]).toBe("0");
        expect(labels.at(-1)).toBe("100");
        expect(labels.length).toBeGreaterThan(2);
    });

    test.tags("desktop");
    test("CA15: many steps: fewer marks, still even; labels thin out when the field is narrow", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'max': 1000, 'tickmarks': true}"/>`
        );
        const ticks = queryOne(`${QTY} .o_range_slider_track`).querySelectorAll(".o_range_slider_tick");
        // Marks at least 8 px apart: far fewer than the 1001 steps, and an even split.
        const width = queryOne(`${QTY} .o_range_slider_track`).clientWidth;
        expect(ticks.length - 1).toBeLessThan(width / 8 + 1);
        expect(1000 % (ticks.length - 1)).toBe(0);
        const wide = queryAllTexts(`${QTY} .o_range_slider_label`).length;
        queryOne(QTY).style.width = "130px";
        await animationFrame();
        await animationFrame();
        const narrow = queryAllTexts(`${QTY} .o_range_slider_label`);
        expect(narrow.length).toBeLessThan(wide);
        expect(narrow[0]).toBe("0");
        expect(narrow.at(-1)).toBe("1,000");
    });

    test.tags("desktop");
    test("CA15: tickmarks_labels gives the number of labels", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider"
                    options="{'end_field': 'qty_to', 'tickmarks': true, 'tickmarks_labels': 5}"/>`
        );
        expect(queryAllTexts(`${QTY} .o_range_slider_label`)).toEqual(["0", "25", "50", "75", "100"]);
    });

    test.tags("desktop");
    test("CA15: no scale when the limits conflict, or without the option", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider" options="{'end_field': 'qty_to', 'min': 50, 'max': 10, 'tickmarks': true}"/>`,
            {extra: `<field name="temp_min" widget="range_slider"/>`}
        );
        expect(`${QTY} .o_range_slider_tick`).toHaveCount(0);
        expect(`${TEMP} .o_range_slider_tick`).toHaveCount(0);
    });

    test.tags("desktop");
    test("CA16: unit after the values, in edit and read mode", async () => {
        await mountForm(
            `<field name="qty_from" widget="range_slider"
                    options="{'end_field': 'qty_to', 'unit': '%', 'editable_tooltip': true}"/>`,
            {
                extra: `<field name="temp_min" widget="range_slider" readonly="1"
                               options="{'end_field': 'temp_max', 'unit': '°C'}"/>`,
            }
        );
        expect(TEXT()).toHaveText("20% – 60%");
        expect(START()).toHaveAttribute("aria-valuetext", "20%");
        expect(TOOLTIP_INPUT("start")).toHaveValue("20");
        expect(`${TOOLTIP("start")} .o_range_slider_tooltip_unit`).toHaveText("%");
        // The unit may be typed too.
        await typeInTooltip("start", "35%");
        expect(TEXT()).toHaveText("35% – 60%");
        expect(`${TEMP} .o_range_slider_readonly`).toHaveText("10.0 °C – 25.0 °C");
    });

    test.tags("desktop");
    test("#4661: a 'to' field not in the view moves and is saved", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE);
        await pressOn(END(), "ArrowRight");
        await clickSave();
        expectSaved("save qty_from=undefined qty_to=61");
    });

    test.tags("desktop");
    test("#4661: an editable 'to' field in the view moves and is saved", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE, {extra: `<field name="qty_to"/>`});
        await pressOn(END(), "ArrowRight");
        await clickSave();
        expectSaved("save qty_from=undefined qty_to=61");
    });

    for (const readonly of ["1", "True"]) {
        test.tags("desktop");
        test(`#4661: readonly="${readonly}" on the 'to' field keeps its handle still`, async () => {
            await mountForm(RANGE, {extra: `<field name="qty_to" readonly="${readonly}"/>`});
            await pressOn(END(), "ArrowRight");
            await dragTo(END(), 0.9);
            expect(TEXT()).toHaveText("20 – 60");
            expect(END()).toHaveAttribute("aria-disabled", "true");
            // The 'from' handle still moves.
            await pressOn(START(), "ArrowRight");
            expect(TEXT()).toHaveText("21 – 60");
        });
    }

    test.tags("desktop");
    test("#4661: a readonly expression on the 'to' field follows the record", async () => {
        watchSave(["qty_to"]);
        await mountForm(RANGE, {
            extra: `<field name="name"/><field name="qty_to" readonly="name == 'lock'"/>`,
        });
        await pressOn(END(), "ArrowRight");
        expect(TEXT()).toHaveText("20 – 61");
        await contains(".o_field_widget[name=name] input").edit("lock");
        await pressOn(END(), "ArrowRight");
        expect(TEXT()).toHaveText("20 – 61");
        await contains(".o_field_widget[name=name] input").edit("free");
        await pressOn(END(), "ArrowRight");
        expect(TEXT()).toHaveText("20 – 62");
        await clickSave();
        expectSaved("save qty_to=62");
    });

    test.tags("desktop");
    test("#4661: the 'to' field before the widget in the view, read-only", async () => {
        await mountForm(`<field name="qty_to" readonly="1"/>${RANGE}`);
        await pressOn(END(), "ArrowRight");
        expect(TEXT()).toHaveText("20 – 60");
    });

    test.tags("desktop");
    test("#4661: two widgets on the same interval, 'to' field not in the view", async () => {
        await mountForm(RANGE, {extra: RANGE});
        await pressOn(`${END()}:eq(0)`, "ArrowRight");
        expect(`${TEXT()}:eq(0)`).toHaveText("20 – 61");
    });

    test.tags("desktop");
    test("#4661: the hidden node the server adds for an expression does not lock", async () => {
        // A field used only by a modifier is added by the server as hidden and read-only.
        watchSave(["qty_to"]);
        await mountForm(RANGE, {extra: `<field name="qty_to" invisible="True" readonly="True"/>`});
        await pressOn(END(), "ArrowRight");
        await clickSave();
        expectSaved("save qty_to=61");
    });

    test.tags("desktop");
    test("#4661: the 'to' handle moves and is saved when also read for a limit", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE, {
            extra: `<field name="temp_min" widget="range_slider" options="{'max_field': 'qty_to'}"/>`,
        });
        await pressOn(END(), "ArrowRight");
        await clickSave();
        expectSaved("save qty_from=undefined qty_to=61");
    });

    for (const [label, extra, saved] of [
        ["not in the view", "", "61"],
        ["editable", `<field name="qty_to"/>`, "61"],
        ["read-only", `<field name="qty_to" readonly="1"/>`, null],
    ]) {
        test.tags("desktop");
        test(`#4661: editable list, 'to' field ${label}`, async () => {
            watchSave(["qty_to"]);
            await mountView({
                type: "list",
                resModel: "range.line",
                arch: `<list editable="bottom">${RANGE}${extra}</list>`,
            });
            await contains(".o_data_row:first .o_data_cell[name=qty_from]").click();
            await pressOn(END(), "ArrowRight");
            await pressOn(START(), "ArrowRight");
            await contains(".o_list_button_save").click();
            expectSaved(`save qty_to=${saved || "undefined"}`);
        });
    }

    test.tags("desktop");
    test("#4661: multi-edit saves a 'to' field that is not in the view", async () => {
        onRpc("range.line", "web_save", ({args}) => expect.step(`save qty_to=${args[1].qty_to}`));
        await mountView({type: "list", resModel: "range.line", arch: `<list multi_edit="1">${RANGE}</list>`});
        await contains(".o_data_row:eq(0) .o_list_record_selector input").click();
        await contains(".o_data_row:eq(1) .o_list_record_selector input").click();
        await contains(".o_data_row:eq(0) .o_data_cell[name=qty_from]").click();
        await pressOn(END(), "ArrowRight");
        await contains(".modal-footer .btn-primary").click();
        expectSaved("save qty_to=61");
    });

    test.tags("desktop");
    test("CA12: compact handles on desktop", async () => {
        await mountForm(RANGE);
        expect(`${QTY} .o_range_slider`).not.toHaveClass("o_range_slider_large");
    });
});

describe("RangeSlider (mobile)", () => {
    test.tags("mobile");
    test("CA12: 44 px handles on small touch screens", async () => {
        await mountForm(RANGE);
        expect(`${QTY} .o_range_slider`).toHaveClass("o_range_slider_large");
        for (const selector of [START(), END()]) {
            const rect = queryOne(selector).getBoundingClientRect();
            expect(rect.width).toBeGreaterThan(43.5);
            expect(rect.height).toBeGreaterThan(43.5);
        }
        expect(`${QTY} .o_range_slider_track`).toHaveStyle({touchAction: "none"});
    });

    test.tags("mobile");
    test("CA3, CA12: dragging a handle with a finger", async () => {
        watchSave(["qty_from", "qty_to"]);
        await mountForm(RANGE);
        await dragTo(END(), 0.8);
        expect(TEXT()).toHaveText("20 – 80");
        await clickSave();
        expectSaved("save qty_from=undefined qty_to=80");
    });
});
