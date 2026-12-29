import {after, expect, test} from "@odoo/hoot";
import {press, queryOne} from "@odoo/hoot-dom";
import {animationFrame} from "@odoo/hoot-mock";
import {clickSave, contains, defineModels, fields, models, mountView, onRpc} from "@web/../tests/web_test_helpers";
import {MarkdownField, createTurndownService} from "@deltatech_markdown_field/fields/markdown_field.esm";

const UNSAFE =
    "# Title\n\n**bold** text\n\n" +
    '<img src="x" onerror="window.__md_probe = true">\n\n' +
    "<script>window.__md_probe = true;</script>\n\n" +
    "[link](javascript:window.__md_probe=true)";

// Strikethrough, a GFM table (alignment, escaped pipe) and a task list, in the
// form turndown writes them back, so a lossless round trip leaves them unchanged.
const GFM =
    "Text ~~tăiat~~ aici\n\n" +
    "| Produs | Cant. |\n| --- | ---: |\n| Palet A \\| B | 2 |\n\n" +
    "-   [x] gata\n-   [ ] de făcut";

function roundTrip(md) {
    const html = MarkdownField.prototype._mdToHtml(md);
    return createTurndownService().turndown(html).trim();
}

class Note extends models.Model {
    _name = "md.note";
    name = fields.Char();
    body = fields.Text();
    _records = [
        {id: 1, name: "unsafe", body: UNSAFE},
        {id: 2, name: "gfm", body: GFM},
    ];
}

defineModels([Note]);

for (const readonly of [false, true]) {
    test(`stored HTML is sanitized before display (readonly=${readonly})`, async () => {
        after(() => delete window.__md_probe);
        await mountView({
            type: "form",
            resModel: "md.note",
            resId: 1,
            arch: `<form><field name="body" widget="markdown" readonly="${readonly}"/></form>`,
        });
        const editor = queryOne(".o_md_editor");
        // Markdown is still rendered
        expect(editor.querySelector("h1")).toHaveText("Title");
        expect(editor.querySelector("strong")).toHaveText("bold");
        // Nothing executable reaches the DOM
        expect(editor.querySelectorAll("script")).toHaveLength(0);
        const attrs = [...editor.querySelectorAll("*")].flatMap((el) => [...el.attributes]);
        expect(attrs.filter((a) => a.name.startsWith("on"))).toEqual([]);
        expect(attrs.filter((a) => /javascript:/i.test(a.value))).toEqual([]);
        expect(window.__md_probe).toBe(undefined);
    });
}

test("strikethrough, tables and task lists survive the Markdown round trip", () => {
    expect(roundTrip(GFM)).toBe(GFM);
});

test("strikethrough from the toolbar is written as Markdown", () => {
    const md = createTurndownService().turndown("<p>a <strike>b</strike> <s>c</s> <del>d</del></p>");
    expect(md).toBe("a ~~b~~ ~~c~~ ~~d~~");
});

test("a table GFM cannot express is kept as HTML", () => {
    const md = createTurndownService().turndown(
        '<table><tbody><tr><td colspan="2">Total</td></tr><tr><td>1</td><td>2</td></tr></tbody></table>'
    );
    expect(md).toInclude("<table>");
    expect(md).toInclude("colspan");
    expect(roundTrip(md)).toBe(md);
});

test("focus and blur in the editor do not rewrite GFM content", async () => {
    let savedValues = null;
    onRpc("web_save", ({args}) => {
        savedValues = args[1];
    });
    await mountView({
        type: "form",
        resModel: "md.note",
        resId: 2,
        arch: `<form><field name="name"/><field name="body" widget="markdown"/></form>`,
    });
    const editor = queryOne(".o_md_editor");
    editor.focus();
    editor.blur();
    await contains(".o_field_widget[name=name] input").edit("gfm edited");
    await clickSave();
    expect(savedValues).toEqual({name: "gfm edited"});
});

/** Opens the record 2 (GFM content) in the editor and collects what is saved. */
async function editNote() {
    const saved = [];
    onRpc("web_save", ({args}) => {
        saved.push(args[1]);
    });
    await mountView({
        type: "form",
        resModel: "md.note",
        resId: 2,
        arch: `<form><field name="name"/><field name="body" widget="markdown"/></form>`,
    });
    return {editor: queryOne(".o_md_editor"), saved};
}

function setContent(editor, html) {
    editor.focus();
    editor.innerHTML = html;
    editor.dispatchEvent(new InputEvent("input", {bubbles: true}));
}

function setCaret(node) {
    const selection = document.getSelection();
    selection.removeAllRanges();
    const range = document.createRange();
    range.selectNodeContents(node);
    range.collapse(false);
    selection.addRange(range);
}

test("the table button writes a table under the paragraph of the caret", async () => {
    const {editor, saved} = await editNote();
    setContent(editor, "<p>before</p><p>after</p>");
    setCaret(editor.firstElementChild);
    await contains(".o_md_toolbar button[title='Table']").click();
    expect([...editor.children].map((el) => el.nodeName)).toEqual(["P", "TABLE", "P"]);
    editor.querySelector("td").textContent = "A|B";
    // A table is not inserted in another table
    await contains(".o_md_toolbar button[title='Table']").click();
    expect(editor.querySelectorAll("table")).toHaveLength(1);
    await clickSave();
    expect(saved).toEqual([
        {
            body:
                "before\n\n| Column 1 | Column 2 | Column 3 |\n| --- | --- | --- |\n" +
                "| A\\|B |  |  |\n|  |  |  |\n\nafter",
        },
    ]);
});

test("Enter in a table goes to the row below and adds one after the last", async () => {
    const {editor} = await editNote();
    const table = editor.querySelector("table");
    expect(table.rows).toHaveLength(2);
    setCaret(table.rows[0].cells[1]);
    await press("Enter");
    expect(table.rows).toHaveLength(2);
    expect(table.rows[1].cells[1].contains(document.getSelection().anchorNode)).toBe(true);
    await press("Enter");
    expect(table.rows).toHaveLength(3);
    expect(table.rows[2].cells).toHaveLength(2);
});

test("a task is ticked in the editor and saved", async () => {
    const {editor, saved} = await editNote();
    const boxes = editor.querySelectorAll("li input[type=checkbox]");
    expect([...boxes].map((box) => box.disabled)).toEqual([false, false]);
    boxes[1].click();
    await clickSave();
    expect(saved).toEqual([{body: GFM.replace("[ ]", "[x]")}]);
});

test("the task list button makes the item a task and back", async () => {
    const {editor, saved} = await editNote();
    setContent(editor, "<ul><li>first</li><li>second</li></ul>");
    setCaret(editor.querySelectorAll("li")[1]);
    await contains(".o_md_toolbar button[title='Task list']").click();
    expect(editor.querySelectorAll("input[type=checkbox]")).toHaveLength(1);
    await contains(".o_md_toolbar button[title='Task list']").click();
    expect(editor.querySelectorAll("input[type=checkbox]")).toHaveLength(0);
    await contains(".o_md_toolbar button[title='Task list']").click();
    // Left by the browser at the end of the line
    editor.querySelectorAll("li")[1].append(document.createElement("br"));
    await clickSave();
    expect(saved).toEqual([{body: "-   first\n-   [ ] second"}]);
});

test("the source mode edits the raw Markdown", async () => {
    const {saved} = await editNote();
    await contains(".o_md_source_toggle").click();
    expect(".o_md_editor").toHaveCount(0);
    expect(".o_md_source").toHaveValue(GFM);
    expect(".o_md_toolbar button[title='Bold']").not.toBeEnabled();
    await contains(".o_md_source").edit("# New\n\n* item", {confirm: false});
    await contains(".o_md_source_toggle").click();
    expect(".o_md_source").toHaveCount(0);
    expect(".o_md_editor h1").toHaveText("New");
    await clickSave();
    // As written, not in the form turndown would give it
    expect(saved).toEqual([{body: "# New\n\n* item"}]);
});

test("what is typed is saved also when the focus stays in the editor", async () => {
    const {editor, saved} = await editNote();
    setContent(editor, "<p>typed</p>");
    expect(document.activeElement).toBe(editor);
    await press(["alt", "s"]);
    await animationFrame();
    expect(saved).toEqual([{body: "typed"}]);
});

test("no toolbar and no ticking in read-only", async () => {
    await mountView({
        type: "form",
        resModel: "md.note",
        resId: 2,
        arch: `<form><field name="body" widget="markdown" readonly="1"/></form>`,
    });
    expect(".o_md_toolbar").toHaveCount(0);
    expect(".o_md_editor input[type=checkbox]:not([disabled])").toHaveCount(0);
});
