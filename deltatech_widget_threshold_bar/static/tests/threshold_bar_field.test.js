import {describe, expect, test} from "@odoo/hoot";
import {queryAll, queryOne} from "@odoo/hoot-dom";
import {defineModels, fields, models, mountView} from "@web/../tests/web_test_helpers";
import {computeThresholdBar} from "@deltatech_widget_threshold_bar/js/threshold_bar_field.esm";

const SUBSCRIPTION = {
    value: 28.75,
    thresholds: [
        {value: 60, label: "60:00"},
        {value: 70, label: "70:00"},
    ],
    max: 84,
    colors: ["#0e7a5f", "#f0b72f", "#e8661a"],
    tooltip: "VIP60: 28:45 / 60:00 / 70:00",
};

class Project extends models.Model {
    name = fields.Char();
    usage = fields.Json();

    _records = [
        {id: 1, name: "Under the first threshold", usage: SUBSCRIPTION},
        {id: 2, name: "Over the limit", usage: {...SUBSCRIPTION, value: 84.93, max: 0}},
        {id: 3, name: "Empty", usage: false},
    ];
}

defineModels([Project]);

function widths(selector) {
    return queryAll(selector).map((el) => parseFloat(el.style.width));
}

describe("computeThresholdBar", () => {
    test("zones, filled part and ticks in percent of the scale", () => {
        const bar = computeThresholdBar(SUBSCRIPTION);
        expect(bar.zones.map((z) => z.width.toFixed(2))).toEqual(["71.43", "11.90", "16.67"]);
        expect(bar.fills.length).toBe(1);
        expect(bar.fills[0].width.toFixed(2)).toBe("34.23");
        expect(bar.fills[0].over).toBe(false);
        expect(bar.ticks.map((t) => t.label)).toEqual(["60:00", "70:00"]);
        // Eticheta pragului din mijloc stă la stânga liniei, a ultimului la dreapta
        expect(bar.ticks.map((t) => t.end)).toEqual([true, false]);
    });

    test("default scale stretches past the value and hatches the part over the limit", () => {
        const bar = computeThresholdBar({...SUBSCRIPTION, value: 84.93, max: 0});
        expect(bar.valueMax.toFixed(2)).toBe((84.93 * 1.05).toFixed(2));
        expect(bar.fills.length).toBe(3);
        expect(bar.fills.map((f) => f.over)).toEqual([false, false, true]);
    });

    test("no value, no bar", () => {
        expect(computeThresholdBar(false)).toBe(null);
    });
});

describe("ThresholdBarField", () => {
    test("renders zones, the filled part, the labels and the tooltip", async () => {
        await mountView({
            resModel: "project",
            resId: 1,
            type: "form",
            arch: `<form><field name="usage" widget="threshold_bar"/></form>`,
        });
        expect(".o_threshold_bar").toHaveCount(1);
        expect(queryOne(".o_threshold_bar").getAttribute("title")).toBe(SUBSCRIPTION.tooltip);
        expect(".o_threshold_bar_zone").toHaveCount(3);
        expect(widths(".o_threshold_bar_fill")).toEqual([34.23]);
        expect(queryAll(".o_threshold_bar_tick").map((el) => el.textContent)).toEqual(["60:00", "70:00"]);
        expect(".o_threshold_bar_mark").toHaveCount(0);
    });

    test("show_labels false: marks on the bar instead of labels", async () => {
        await mountView({
            resModel: "project",
            resId: 2,
            type: "form",
            arch: `<form><field name="usage" widget="threshold_bar" options="{'show_labels': false}"/></form>`,
        });
        expect(".o_threshold_bar_tick").toHaveCount(0);
        expect(".o_threshold_bar_mark").toHaveCount(2);
        expect(".o_threshold_bar_fill_over").toHaveCount(1);
    });

    test("empty value renders nothing", async () => {
        await mountView({
            resModel: "project",
            resId: 3,
            type: "form",
            arch: `<form><field name="usage" widget="threshold_bar"/></form>`,
        });
        expect(".o_threshold_bar").toHaveCount(0);
    });
});
