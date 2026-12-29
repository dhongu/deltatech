/** @odoo-module **/

import {Component, onPatched, proxy, signal, t, useProps} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";
import {TranslationButton} from "@web/views/fields/translation/translation";
import {useAutoresize} from "@web/core/utils/autoresize";
import {useBus} from "@web/core/utils/hooks";
import {useLayoutEffect} from "@web/owl2/utils";
import {addGfmRules} from "./turndown_gfm_rules.esm";

/**
 * Turndown configured for the Markdown this widget stores, GFM rules included.
 * Returns null when the vendored library is not loaded.
 */
export function createTurndownService() {
    const Turndown = window.TurndownService;
    if (!Turndown) {
        return null;
    }
    return addGfmRules(
        new Turndown({
            headingStyle: "atx",
            codeBlockStyle: "fenced",
            bulletListMarker: "-",
            emDelimiter: "*",
            hr: "---",
        })
    );
}

const TASK_CHECKBOX = ":scope > input[type=checkbox], :scope > p:first-child > input[type=checkbox]";
const TABLE_COLUMNS = 3;
const TABLE_ROWS = 2;

/**
 * Field widget "markdown".
 *
 * Stochează Markdown brut într-un câmp Text, dar oferă editare WYSIWYG:
 *  - la încărcare: Markdown -> HTML (marked) și se pune în contenteditable;
 *  - la salvare (blur): HTML -> Markdown (turndown) și se scrie în înregistrare;
 *  - în modul Sursă, un textarea arată direct Markdown-ul brut.
 *
 * Librăriile marked / turndown sunt vendorizate ca build-uri UMD și expuse pe
 * globalThis (window.marked / window.TurndownService), la fel ca alte module
 * Terrabit care folosesc librării terțe (vezi deltatech_chatter + split.js).
 */
export class MarkdownField extends Component {
    static template = "deltatech_markdown_field.MarkdownField";
    static components = {TranslationButton};
    // Owl 3: "static props" / "static defaultProps" aruncă eroare la construcție -> useProps.
    props = useProps({
        ...standardFieldProps,
        minHeight: t.number().optional(160),
        placeholder: t.string().optional(),
    });
    // Owl 3: useRef nu mai există -> signal.ref() + t-ref="this.editorRef".
    editorRef = signal.ref();
    sourceRef = signal.ref();
    state = proxy({source: false});

    setup() {
        // Markdown-ul reflectat în acest moment în editor; folosit ca să nu
        // suprascriem ce tastează utilizatorul și să detectăm schimbările externe.
        this._lastMarkdown = null;
        // Doar ce a modificat utilizatorul se scrie înapoi: altfel simpla trecere prin
        // editor ar rescrie Markdown-ul salvat în forma produsă de turndown.
        this._edited = false;
        this._turndownService = this._buildTurndown();

        useAutoresize(this.sourceRef, {minimumHeight: this.props.minHeight});
        // Salvarea din tastatură nu scoate focusul din editor, deci nu trece prin blur
        useBus(this.props.record.model.bus, "NEED_LOCAL_CHANGES", ({detail}) => detail.proms.push(this._commit()));
        useLayoutEffect(
            () => this._renderFromValue(),
            () => [this.showSource, this.readonly]
        );
        onPatched(() => {
            // Schimbare venită din afară (discard, onchange, schimbare de record):
            // reîncărcăm editorul, dar niciodată cât timp utilizatorul scrie în el.
            if (this.markdownValue !== this._lastMarkdown && !this._hasFocus()) {
                this._renderFromValue();
            }
        });
    }

    get markdownValue() {
        return this.props.record.data[this.props.name] || "";
    }

    get readonly() {
        return this.props.readonly;
    }

    get showSource() {
        return this.state.source && !this.readonly;
    }

    get isTranslatable() {
        return this.props.record.fields[this.props.name].translate;
    }

    // ------------------------------------------------------------------
    // Conversii Markdown <-> HTML
    // ------------------------------------------------------------------
    _buildTurndown() {
        return createTurndownService();
    }

    _mdToHtml(md) {
        if (!md) {
            return "";
        }
        // Marked lets raw HTML through, and a Text field is not sanitized on the
        // server: the HTML goes through DOMPurify (shipped in web.assets_backend)
        // before it reaches the DOM, including for values already stored.
        if (window.marked && window.DOMPurify) {
            return window.DOMPurify.sanitize(window.marked.parse(md, {breaks: true, gfm: true}));
        }
        const div = document.createElement("div");
        div.textContent = md;
        return `<p>${div.innerHTML}</p>`;
    }

    _htmlToMd(html) {
        if (this._turndownService) {
            // The browser types a non-breaking space after a new checkbox, and "[ ]&nbsp;" is not a task
            // and the <br> it leaves at the end of a line would be a line break in Markdown
            const clean = html
                .replace(/(<input[^>]*type="checkbox"[^>]*>)(?:&nbsp;|\s)+/g, "$1 ")
                .replace(/<br>(?=<\/(?:li|p)>)/g, "");
            return this._turndownService.turndown(clean).trim();
        }
        // Fallback degradat: text simplu.
        const div = document.createElement("div");
        div.innerHTML = html;
        return (div.textContent || "").trim();
    }

    // ------------------------------------------------------------------
    // Sincronizare editor <-> înregistrare
    // ------------------------------------------------------------------
    _hasFocus() {
        const el = this.showSource ? this.sourceRef() : this.editorRef();
        return Boolean(el) && el.contains(document.activeElement);
    }

    _renderFromValue() {
        const el = this.showSource ? this.sourceRef() : this.editorRef();
        if (!el) {
            return;
        }
        if (this.showSource) {
            el.value = this.markdownValue;
        } else {
            el.innerHTML = this._mdToHtml(this.markdownValue);
            if (!this.readonly) {
                // Marked renders the tasks disabled; in the editor they can be ticked
                el.querySelectorAll("input[type=checkbox]").forEach((box) => box.removeAttribute("disabled"));
            }
        }
        this._lastMarkdown = this.markdownValue;
        this._setEdited(false);
    }

    async _commit() {
        const el = this.showSource ? this.sourceRef() : this.editorRef();
        if (!el || this.readonly || !this._edited) {
            return;
        }
        const md = this.showSource ? el.value : this._htmlToMd(el.innerHTML);
        this._edited = false;
        if (md !== this._lastMarkdown) {
            this._lastMarkdown = md;
            await this.props.record.update({[this.props.name]: md});
        }
        if (!this._edited) {
            this.props.record.model.bus.trigger("FIELD_IS_DIRTY", false);
        }
    }

    /** Tells the form too, so that the Save button is shown while the user is still writing. */
    _setEdited(edited) {
        if (this._edited !== edited) {
            this._edited = edited;
            this.props.record.model.bus.trigger("FIELD_IS_DIRTY", edited);
        }
    }

    onBlur() {
        this._commit();
    }

    onInput(ev) {
        this._setEdited(true);
        if (ev.inputType === "insertParagraph") {
            // Enter in a task: the new item is a task too
            const item = this._closest("li");
            const previous = item && item.previousElementSibling;
            if (previous && previous.querySelector(TASK_CHECKBOX) && !item.querySelector(TASK_CHECKBOX)) {
                this._addCheckbox(item);
            }
        }
    }

    onChange(ev) {
        if (ev.target.type === "checkbox") {
            // InnerHTML has the attribute, not the state of the checkbox
            ev.target.toggleAttribute("checked", ev.target.checked);
            this._setEdited(true);
            this._commit();
        }
    }

    onKeydown(ev) {
        if (ev.key !== "Enter" || ev.shiftKey || ev.ctrlKey || ev.altKey || ev.metaKey || ev.isComposing) {
            return;
        }
        const cell = this._closest("td, th");
        if (cell) {
            // A new line in a cell cannot be written in Markdown: go to the row below
            ev.preventDefault();
            this._goToRowBelow(cell);
            return;
        }
        const item = this._closest("li");
        const checkbox = item && item.querySelector(TASK_CHECKBOX);
        if (checkbox && !item.textContent.trim()) {
            // Enter in an empty task ends the list
            ev.preventDefault();
            this._removeCheckbox(item);
            this._exec(item.parentNode.nodeName === "OL" ? "insertOrderedList" : "insertUnorderedList");
        }
    }

    async onToggleSource() {
        await this._commit();
        this.state.source = !this.state.source;
    }

    // ------------------------------------------------------------------
    // Selecția din editor
    // ------------------------------------------------------------------
    /** The closest ancestor of the caret that matches, inside the editor. */
    _closest(selector) {
        const node = document.getSelection().anchorNode;
        const element = node && (node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement);
        const found = element && element.closest(selector);
        return found && this.editorRef().contains(found) ? found : null;
    }

    _setCaret(node, {select = false} = {}) {
        const range = document.createRange();
        range.selectNodeContents(node);
        if (!select) {
            range.collapse(false);
        }
        const selection = document.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
    }

    // ------------------------------------------------------------------
    // Bara de unelte (contenteditable + execCommand)
    //
    // execCommand este deprecat dar rămâne universal funcțional pentru
    // editarea unui contenteditable; e compromisul pragmatic pentru un
    // WYSIWYG ușor, fără a cupla widget-ul de editorul html nativ Odoo.
    // ------------------------------------------------------------------
    _exec(command, value = null) {
        if (this.readonly) {
            return;
        }
        this.editorRef().focus();
        document.execCommand(command, false, value);
    }

    onToolbar(command, value = null) {
        // Mousedown.prevent păstrează selecția din editor (butonul nu fură focusul).
        if (command === "createLink") {
            // eslint-disable-next-line no-alert -- prompt intenționat pentru introducerea URL-ului în WYSIWYG-ul ușor
            const url = window.prompt(_t("Link address (URL):"), "https://");
            if (url) {
                this._exec("createLink", url);
            }
            return;
        }
        this._exec(command, value);
    }

    // ------------------------------------------------------------------
    // Tabele și sarcini
    // ------------------------------------------------------------------
    onInsertTable() {
        const editor = this.editorRef();
        editor.focus();
        if (this._closest("table")) {
            return;
        }
        const table = document.createElement("table");
        const header = table.createTHead().insertRow();
        for (let i = 1; i <= TABLE_COLUMNS; i++) {
            const cell = document.createElement("th");
            cell.textContent = _t("Column %s", i);
            header.append(cell);
        }
        const body = table.createTBody();
        for (let i = 0; i < TABLE_ROWS; i++) {
            this._addRow(body, TABLE_COLUMNS);
        }
        // After the paragraph or list of the caret: a table inside them is not valid Markdown
        let block = document.getSelection().anchorNode;
        while (block && block !== editor && block.parentNode !== editor) {
            block = block.parentNode;
        }
        if (block && block !== editor && editor.contains(block)) {
            block.after(table);
        } else {
            editor.append(table);
        }
        if (!table.nextElementSibling) {
            // Room to write below the table
            const paragraph = document.createElement("p");
            paragraph.append(document.createElement("br"));
            table.after(paragraph);
        }
        this._setEdited(true);
        this._setCaret(header.cells[0], {select: true});
    }

    _addRow(section, columns) {
        const row = section.insertRow();
        for (let i = 0; i < columns; i++) {
            row.insertCell().append(document.createElement("br"));
        }
        return row;
    }

    _goToRowBelow(cell) {
        const table = cell.closest("table");
        const row = cell.parentNode;
        let below = table.rows[row.rowIndex + 1];
        if (!below) {
            below = this._addRow(table.tBodies[0] || table.createTBody(), row.cells.length);
            this._setEdited(true);
        }
        this._setCaret(below.cells[Math.min(cell.cellIndex, below.cells.length - 1)]);
    }

    onTaskList() {
        this.editorRef().focus();
        if (this._closest("table")) {
            return;
        }
        let items = this._selectedItems();
        if (!items.length) {
            this._exec("insertUnorderedList");
            items = this._selectedItems();
        }
        const tasks = items.filter((item) => item.querySelector(TASK_CHECKBOX));
        if (items.length && tasks.length === items.length) {
            tasks.forEach((item) => this._removeCheckbox(item));
        } else {
            items.filter((item) => !tasks.includes(item)).forEach((item) => this._addCheckbox(item));
        }
        this._setEdited(true);
    }

    _selectedItems() {
        const selection = document.getSelection();
        if (selection.isCollapsed) {
            const item = this._closest("li");
            return item ? [item] : [];
        }
        const range = selection.getRangeAt(0);
        return [...this.editorRef().querySelectorAll("li")].filter((item) => range.intersectsNode(item));
    }

    _addCheckbox(item) {
        const first = item.firstElementChild;
        const target = first && first.nodeName === "P" ? first : item;
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        const space = document.createTextNode("\u00a0");
        const empty = !item.textContent.trim();
        target.prepend(checkbox, space);
        if (empty) {
            this._setCaret(space);
        }
    }

    _removeCheckbox(item) {
        const checkbox = item.querySelector(TASK_CHECKBOX);
        const text = checkbox.nextSibling;
        if (text && text.nodeType === Node.TEXT_NODE) {
            text.data = text.data.trimStart();
        }
        checkbox.remove();
        if (!item.textContent) {
            item.replaceChildren(document.createElement("br"));
            this._setCaret(item);
        }
    }

    onFormatBlock(tag) {
        // Toggle: dacă suntem deja în blocul respectiv, revenim la paragraf.
        this._exec("formatBlock", `<${tag}>`);
    }
}

export const markdownField = {
    component: MarkdownField,
    displayName: _t("Markdown"),
    supportedTypes: ["text"],
    supportedOptions: [
        {
            label: _t("Minimum height"),
            name: "min_height",
            type: "number",
        },
    ],
    extractProps: ({options, attrs, placeholder}) => ({
        minHeight: options.min_height ? Number(options.min_height) : undefined,
        placeholder: placeholder || attrs.placeholder || undefined,
    }),
};

registry.category("fields").add("markdown", markdownField);
