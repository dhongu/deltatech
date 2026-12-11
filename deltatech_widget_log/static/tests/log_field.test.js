/** @odoo-module **/

import {describe, expect, test} from "@odoo/hoot";
import {entryText, normalizeLog} from "@deltatech_widget_log/js/log_field.esm";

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
