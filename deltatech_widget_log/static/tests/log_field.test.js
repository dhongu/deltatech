/** @odoo-module **/

import {describe, expect, test} from "@odoo/hoot";
import {entryText, maxHeightStyle, normalizeLog} from "@deltatech_widget_log/js/log_field.esm";

describe.current.tags("desktop");

test("normalizeLog accepts the wrapper and a bare list", () => {
    const entries = [{level: "info", title: [{text: "a"}]}];
    expect(normalizeLog({version: 1, entries})).toEqual(entries);
    expect(normalizeLog(entries)).toEqual(entries);
    expect(normalizeLog(false)).toEqual([]);
});

test("entryText joins the segments", () => {
    expect(entryText({title: [{text: "Receipt: "}, {text: "DEP/IN/1", style: "doc"}]})).toBe("Receipt: DEP/IN/1");
});

test("maxHeightStyle accepts only CSS lengths", () => {
    expect(maxHeightStyle("400px")).toBe("max-height: 400px; overflow-y: auto;");
    expect(maxHeightStyle(" 50vh ")).toBe("max-height: 50vh; overflow-y: auto;");
    expect(maxHeightStyle("20.5rem")).toBe("max-height: 20.5rem; overflow-y: auto;");
    expect(maxHeightStyle("abc")).toBe("");
    expect(maxHeightStyle("400px; color: red")).toBe("");
    expect(maxHeightStyle(undefined)).toBe("");
});
