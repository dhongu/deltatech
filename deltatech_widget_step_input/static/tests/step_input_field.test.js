import {advanceTime, describe, expect, test} from "@odoo/hoot";
import {pointerDown, pointerUp, press, queryOne} from "@odoo/hoot-dom";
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
import {REPEAT_DELAY, REPEAT_INTERVAL} from "@deltatech_widget_step_input/js/step_input_field.esm";

class Uom extends models.Model {
    _name = "step.uom";
    name = fields.Char();
    _records = [
        {id: 1, name: "Units"},
        {id: 2, name: "kg"},
    ];
}

class Line extends models.Model {
    _name = "step.line";
    name = fields.Char();
    qty = fields.Integer({string: "Quantity"});
    weight = fields.Float({string: "Weight", digits: [16, 2]});
    qty_max = fields.Float({string: "Max quantity"});
    uom_id = fields.Many2one({string: "UoM", relation: "step.uom"});
    _records = [
        {id: 1, name: "Line 1", qty: 3, weight: 0.2, qty_max: 4, uom_id: 1},
        {id: 2, name: "Line 2", qty: 1, weight: 1.5, qty_max: 2, uom_id: 2},
    ];
}

const {ResCompany, ResPartner, ResUsers} = webModels;

defineModels([Uom, Line, ResCompany, ResPartner, ResUsers]);

const QTY = ".o_field_widget[name=qty]";
const PLUS = `${QTY} .o_step_input_increase`;
const MINUS = `${QTY} .o_step_input_decrease`;
const INPUT = `${QTY} input`;

function formArch(fieldNode, extra = "") {
    return `<form><sheet><group>${fieldNode}${extra}</group></sheet></form>`;
}

async function mountForm(fieldNode, {extra = "", resId = 1} = {}) {
    await mountView({
        type: "form",
        resModel: "step.line",
        resId,
        arch: formArch(fieldNode, extra),
    });
}

/** Focuses the input of the widget holding `selector`: the buttons are shown only then. */
function focusWidget(selector) {
    queryOne(selector).closest(".o_step_input").querySelector("input").focus();
}

/** Presses a step button with the pointer, as a short tap. */
async function tap(selector) {
    focusWidget(selector);
    await animationFrame();
    await pointerDown(selector);
    await pointerUp(selector);
    await animationFrame();
}

describe("StepInput (desktop)", () => {
    test.tags("desktop");
    test("CA1: minus button, input and plus button", async () => {
        await mountForm(`<field name="qty" widget="step_input"/>`);
        expect(`${QTY} .o_step_input`).toHaveCount(1);
        expect(`${QTY} .o_step_input > *:eq(0)`).toHaveClass("o_step_input_decrease");
        expect(`${QTY} .o_step_input > *:eq(1)`).toHaveClass("o_step_input_value");
        expect(`${QTY} .o_step_input > *:eq(2)`).toHaveClass("o_step_input_increase");
        expect(INPUT).toHaveValue("3");
        // Out of the Tab order, so Tab goes from field to field.
        expect(PLUS).toHaveAttribute("tabindex", "-1");
        // The buttons appear only while the field has the focus.
        expect(PLUS).not.toBeVisible();
        expect(MINUS).not.toBeVisible();
        await contains(INPUT).focus();
        expect(PLUS).toBeVisible();
        expect(MINUS).toBeVisible();
        // Standard alignment of the input, not centred.
        expect(INPUT).not.toHaveClass("text-center");
    });

    test.tags("desktop");
    test("CA2: + and - change the value by one step and the record follows", async () => {
        onRpc("step.line", "web_save", ({args}) => {
            expect.step(`save qty=${args[1].qty}`);
        });
        await mountForm(`<field name="qty" widget="step_input"/>`);
        await tap(PLUS);
        expect(INPUT).toHaveValue("4");
        await tap(MINUS);
        await tap(MINUS);
        expect(INPUT).toHaveValue("2");
        await clickSave();
        expect.verifySteps(["save qty=2"]);
    });

    test.tags("desktop");
    test("CA3: float step rounded to the field precision", async () => {
        await mountView({
            type: "form",
            resModel: "step.line",
            resId: 1,
            arch: formArch(`<field name="weight" widget="step_input" options="{'step': 0.1}"/>`),
        });
        const plus = ".o_field_widget[name=weight] .o_step_input_increase";
        await tap(plus);
        await tap(plus);
        await tap(plus);
        expect(".o_field_widget[name=weight] input").toHaveValue("0.50");
    });

    test.tags("desktop");
    test("CA4: buttons disabled at the fixed bounds", async () => {
        await mountForm(`<field name="qty" widget="step_input" options="{'min': 0, 'max': 5}"/>`, {
            resId: 2,
        });
        expect(MINUS).toBeEnabled();
        await tap(MINUS);
        expect(INPUT).toHaveValue("0");
        expect(MINUS).not.toBeEnabled();
        expect(PLUS).toBeEnabled();
        await contains(INPUT).edit("5");
        expect(PLUS).not.toBeEnabled();
        expect(MINUS).toBeEnabled();
    });

    test.tags("desktop");
    test("CA5: max read from another field of the record", async () => {
        await mountForm(`<field name="qty" widget="step_input" options="{'max_field': 'qty_max'}"/>`, {
            extra: `<field name="qty_max"/>`,
            resId: 2,
        });
        await tap(PLUS);
        expect(INPUT).toHaveValue("2");
        expect(PLUS).not.toBeEnabled();
        await contains(".o_field_widget[name=qty_max] input").edit("4");
        expect(PLUS).toBeEnabled();
        await tap(PLUS);
        expect(INPUT).toHaveValue("3");
    });

    test.tags("desktop");
    test("CA5: the stricter of the fixed bound and the field bound wins", async () => {
        await mountForm(
            `<field name="qty" widget="step_input" options="{'max': 10, 'max_field': 'qty_max', 'min': 1}"/>`,
            {extra: `<field name="qty_max"/>`, resId: 2}
        );
        // Min 1 (fixed) and value 1 → - disabled; max 2 (field) is stricter than 10.
        expect(MINUS).not.toBeEnabled();
        await tap(PLUS);
        expect(PLUS).not.toBeEnabled();
    });

    test.tags("desktop");
    test("CA6: holding + repeats the step until released or at the bound", async () => {
        await mountForm(`<field name="qty" widget="step_input" options="{'max': 20}"/>`);
        focusWidget(PLUS);
        await animationFrame();
        await pointerDown(PLUS);
        await animationFrame();
        expect(INPUT).toHaveValue("4");
        await advanceTime(REPEAT_DELAY + 3 * REPEAT_INTERVAL);
        await animationFrame();
        expect(INPUT).toHaveValue("7");
        await pointerUp(PLUS);
        await advanceTime(5 * REPEAT_INTERVAL);
        await animationFrame();
        expect(INPUT).toHaveValue("7");

        // Holding up to the bound stops there.
        await contains(INPUT).edit("18");
        focusWidget(PLUS);
        await animationFrame();
        await pointerDown(PLUS);
        await advanceTime(REPEAT_DELAY + 10 * REPEAT_INTERVAL);
        await animationFrame();
        expect(INPUT).toHaveValue("20");
        expect(PLUS).not.toBeEnabled();
        await pointerUp(document.body);
    });

    test.tags("desktop");
    test("CA7: a typed value outside the bounds is brought back to the bound", async () => {
        await mountForm(`<field name="qty" widget="step_input" options="{'min': 1, 'max': 5}"/>`);
        await contains(INPUT).edit("9");
        expect(INPUT).toHaveValue("5");
        await contains(INPUT).edit("-3");
        expect(INPUT).toHaveValue("1");
        await contains(INPUT).edit("4");
        expect(INPUT).toHaveValue("4");
    });

    test.tags("desktop");
    test("CA7: a typed value not yet committed is stepped from", async () => {
        await mountForm(`<field name="qty" widget="step_input"/>`);
        await contains(INPUT).edit("10", {confirm: false});
        await tap(PLUS);
        expect(INPUT).toHaveValue("11");
    });

    test.tags("desktop");
    test("CA8: arrows and wheel do nothing, PageUp / PageDown step", async () => {
        await mountForm(`<field name="qty" widget="step_input"/>`);
        await contains(INPUT).focus();
        await press("ArrowUp");
        await press("ArrowDown");
        queryOne(INPUT).dispatchEvent(new WheelEvent("wheel", {deltaY: -100, bubbles: true}));
        await animationFrame();
        expect(INPUT).toHaveValue("3");
        expect(queryOne(INPUT).type).toBe("text");
        await press("PageUp");
        await animationFrame();
        expect(INPUT).toHaveValue("4");
        await press("PageDown");
        await press("PageDown");
        await animationFrame();
        expect(INPUT).toHaveValue("2");
    });

    test.tags("desktop");
    test("CA9: readonly shows only the value and the unit", async () => {
        await mountForm(`<field name="qty" widget="step_input" readonly="1" options="{'uom_field': 'uom_id'}"/>`, {
            extra: `<field name="uom_id"/>`,
        });
        expect(`${QTY} .o_step_input`).toHaveCount(0);
        expect(`${QTY} button`).toHaveCount(0);
        expect(`${QTY} .o_step_input_readonly > span:eq(0)`).toHaveText("3");
        expect(`${QTY} .o_step_input_readonly .o_step_input_uom`).toHaveText("Units");
    });

    test.tags("desktop");
    test("CA10: required marker and invalid value as on a standard field", async () => {
        await mountForm(`<field name="qty" widget="step_input" required="1"/>`);
        expect(QTY).toHaveClass("o_required_modifier");
        await contains(INPUT).edit("abc");
        expect(QTY).toHaveClass("o_field_invalid");
    });

    test.tags("desktop");
    test("CA11: the unit of the record follows the value", async () => {
        await mountForm(`<field name="qty" widget="step_input" options="{'uom_field': 'uom_id'}"/>`, {
            extra: `<field name="uom_id"/>`,
            resId: 2,
        });
        expect(`${QTY} .o_step_input_uom`).toHaveText("kg");
    });

    test.tags("desktop");
    test("CA12: in an editable list the edited row is stepped and saved", async () => {
        onRpc("step.line", "web_save", ({args}) => {
            expect.step(`save ${args[0]} qty=${args[1].qty}`);
        });
        await mountView({
            type: "list",
            resModel: "step.line",
            arch: `<list editable="bottom">
                <field name="name"/>
                <field name="qty" widget="step_input" options="{'min': 0, 'uom_field': 'uom_id'}"/>
                <field name="uom_id"/>
            </list>`,
        });
        // Not edited: plain value, no buttons.
        expect(".o_data_row:eq(0) .o_step_input").toHaveCount(0);
        await contains(".o_data_row:eq(0) .o_data_cell:eq(1)").click();
        expect(".o_data_row:eq(0) .o_step_input").toHaveCount(1);
        await tap(".o_data_row:eq(0) .o_step_input_increase");
        expect(".o_data_row:eq(0) .o_step_input_value").toHaveValue("4");
        await contains(".o_list_view .o_list_button_save").click();
        expect.verifySteps(["save 1 qty=4"]);
        expect(".o_data_row:eq(0) .o_data_cell:eq(1) .o_step_input_uom").toHaveText("Units");
    });

    test.tags("desktop");
    test("CA13: compact buttons on desktop", async () => {
        await mountForm(`<field name="qty" widget="step_input"/>`);
        expect(`${QTY} .o_step_input`).not.toHaveClass("o_step_input_large");
    });
});

describe("StepInput (mobile)", () => {
    test.tags("mobile");
    test("CA13: 44 px touch targets on small screens", async () => {
        await mountForm(`<field name="qty" widget="step_input"/>`);
        expect(`${QTY} .o_step_input`).toHaveClass("o_step_input_large");
        await contains(INPUT).focus();
        for (const selector of [PLUS, MINUS]) {
            const rect = queryOne(selector).getBoundingClientRect();
            expect(rect.width).toBeGreaterThan(43.5);
            expect(rect.height).toBeGreaterThan(43.5);
        }
    });

    test.tags("mobile");
    test("CA2: tapping + and - on mobile", async () => {
        await mountForm(`<field name="qty" widget="step_input"/>`);
        await tap(PLUS);
        await tap(PLUS);
        await tap(MINUS);
        expect(INPUT).toHaveValue("4");
    });
});
