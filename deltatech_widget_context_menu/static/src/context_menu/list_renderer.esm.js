/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {onMounted, onWillUnmount} from "@odoo/owl";
import {browser} from "@web/core/browser/browser";
import {_t} from "@web/core/l10n/translation";
import {formatDate, serializeDate, serializeDateTime} from "@web/core/l10n/dates";
import {usePopover} from "@web/core/popover/popover_hook";
import {useService} from "@web/core/utils/hooks";
import {patch} from "@web/core/utils/patch";
import {GROUPABLE_TYPES} from "@web/search/utils/misc";
import {ListRenderer} from "@web/views/list/list_renderer";
import {ListContextMenu} from "./context_menu.esm";

// Field types whose value can be turned into a filter on the clicked value.
const FILTERABLE_TYPES = [
    "boolean",
    "char",
    "date",
    "datetime",
    "float",
    "integer",
    "many2one",
    "monetary",
    "selection",
    "text",
];
const MAX_LABEL_LENGTH = 40;

function shorten(text) {
    return text.length > MAX_LABEL_LENGTH ? `${text.slice(0, MAX_LABEL_LENGTH - 1)}…` : text;
}

/**
 * The record of a list (grouped or not) with the given datapoint id.
 */
function findRecord(list, id) {
    if (list.isGrouped) {
        for (const group of list.groups) {
            const record = !group.isFolded && findRecord(group.list, id);
            if (record) {
                return record;
            }
        }
        return null;
    }
    return list.records.find((record) => record.id === id) || null;
}

function equality(name, value, label) {
    return {label, domain: [[name, "=", value]], excludeDomain: [[name, "!=", value]]};
}

// The label and the domains of the clicked value, per field type.
const CONDITIONS = {
    many2one: (name, field, value) => equality(name, value.id, value.display_name || String(value.id)),
    selection: (name, field, value) => {
        const option = (field.selection || []).find(([key]) => key === value);
        return equality(name, value, option ? option[1] : String(value));
    },
    boolean: (name, field, value) => equality(name, value, value ? _t("Yes") : _t("No")),
    date: (name, field, value) => equality(name, serializeDate(value), formatDate(value)),
    datetime: (name, field, value) => {
        // The whole day of the value, in the user's time zone.
        const start = serializeDateTime(value.startOf("day"));
        const end = serializeDateTime(value.endOf("day"));
        return {
            label: formatDate(value),
            domain: ["&", [name, ">=", start], [name, "<=", end]],
            excludeDomain: ["|", "|", [name, "=", false], [name, "<", start], [name, ">", end]],
        };
    },
};

function isEmptyValue(field, value) {
    return field.type !== "boolean" && [false, null, undefined, ""].includes(value);
}

/**
 * The condition on the clicked value: domain, opposite domain and the label of the value;
 * null when the field cannot be filtered on.
 */
function getCondition(name, field, value, cell) {
    if (!FILTERABLE_TYPES.includes(field.type) || field.searchable === false) {
        return null;
    }
    if (isEmptyValue(field, value)) {
        return {empty: true, label: "", domain: [[name, "=", false]], excludeDomain: [[name, "!=", false]]};
    }
    const condition = CONDITIONS[field.type];
    if (condition) {
        return condition(name, field, value);
    }
    // Texts and numbers are filtered on the stored value, shown as in the cell.
    return equality(name, value, (cell.innerText || "").trim() || String(value));
}

patch(ListRenderer.prototype, {
    setup() {
        super.setup(...arguments);
        this.contextMenuAction = useService("action");
        this.contextMenuAnchor = null;
        this.contextMenuPopover = usePopover(ListContextMenu, {
            arrow: false,
            position: "bottom-start",
            popoverClass: "o-dropdown--menu dropdown-menu d-block o_list_context_menu_popover",
            onClose: () => this.removeContextMenuAnchor(),
        });
        this.onContextMenu = this.onContextMenu.bind(this);
        this.closeContextMenu = this.closeContextMenu.bind(this);
        onMounted(() => {
            this.contextMenuRoot = this.rootRef();
            this.contextMenuRoot?.addEventListener("contextmenu", this.onContextMenu);
        });
        onWillUnmount(() => {
            this.contextMenuRoot?.removeEventListener("contextmenu", this.onContextMenu);
            this.closeContextMenu();
        });
    },

    // ------------------------------------------------------------------------
    // Opening and closing
    // ------------------------------------------------------------------------

    onContextMenu(ev) {
        // Shift / Ctrl / Cmd + right-click keep the browser's own menu.
        if (ev.shiftKey || ev.ctrlKey || ev.metaKey || this.props.list.model.useSampleModel) {
            return;
        }
        const target = ev.target;
        if (target.closest("input, textarea, select, [contenteditable='true']")) {
            return;
        }
        const cell = target.closest("tr.o_data_row > td.o_data_cell");
        const row = cell?.parentElement;
        if (!cell || !this.contextMenuRoot?.contains(cell)) {
            return;
        }
        const record = findRecord(this.props.list, row.dataset.id);
        // The row being edited keeps the browser menu. ``record.isInEdition`` is not used: in an
        // editable one2many of a form in edition, it is true on every line, not only the open one.
        if (!record || row.classList.contains("o_selected_row")) {
            return;
        }
        const clicked = this.getContextMenuField(record, cell, target);
        if (!clicked) {
            return;
        }
        const sections = this.getContextMenuSections(record, clicked.column, clicked.element);
        if (!sections.length) {
            return;
        }
        ev.preventDefault();
        this.openContextMenu(ev.clientX, ev.clientY, sections);
    },

    /**
     * The clicked field and the element showing its value. A cell can be a single field or a
     * column group (several fields stacked in one cell, e.g. the lines of a sale order): there,
     * the field is the one under the cursor, or the only one shown in the cell.
     */
    getContextMenuField(record, cell, target) {
        const column = this.allColumns.find((col) => col.id === cell.dataset.columnId);
        if (column?.type === "field") {
            return {column, element: cell};
        }
        if (column?.type !== "column_group") {
            return null;
        }
        const visible = this.getVisibleColumnGroupFields(column, record);
        const fieldElement = target.closest("[data-field-name]");
        const fieldInfo = fieldElement
            ? visible.find((info) => info.name === fieldElement.dataset.fieldName)
            : visible.length === 1 && visible[0];
        if (!fieldInfo) {
            return null;
        }
        const element = fieldElement || cell.querySelector(`[data-field-name='${fieldInfo.name}']`) || cell;
        return {column: {...fieldInfo, label: fieldInfo.string}, element};
    },

    openContextMenu(x, y, sections) {
        this.closeContextMenu();
        const anchor = document.createElement("div");
        anchor.className = "o_list_context_menu_anchor";
        anchor.style.left = `${x}px`;
        anchor.style.top = `${y}px`;
        document.body.appendChild(anchor);
        this.contextMenuAnchor = anchor;
        browser.addEventListener("scroll", this.closeContextMenu, {capture: true});
        browser.addEventListener("resize", this.closeContextMenu);
        this.contextMenuPopover.open(anchor, {sections});
    },

    closeContextMenu() {
        if (this.contextMenuPopover?.isOpen) {
            this.contextMenuPopover.close();
        }
        this.removeContextMenuAnchor();
    },

    removeContextMenuAnchor() {
        browser.removeEventListener("scroll", this.closeContextMenu, {capture: true});
        browser.removeEventListener("resize", this.closeContextMenu);
        this.contextMenuAnchor?.remove();
        this.contextMenuAnchor = null;
    },

    // ------------------------------------------------------------------------
    // Entries
    // ------------------------------------------------------------------------

    /**
     * The search model of the list itself, or null in a list without a search bar
     * (a one2many / many2many list inside a form).
     */
    get contextMenuSearchModel() {
        const searchModel = this.env.searchModel;
        if (this.isX2Many || !searchModel || searchModel.resModel !== this.props.list.resModel) {
            return null;
        }
        return searchModel;
    },

    getContextMenuSections(record, column, cell) {
        const field = record.fields[column.name];
        const value = record.data[column.name];
        const fieldLabel = column.label || field.string || column.name;
        const valueItems = [
            ...this.getContextMenuSearchItems(column.name, field, value, cell, fieldLabel),
            ...this.getContextMenuCopyItems(field, value, cell),
        ];
        return [
            valueItems.length && {title: fieldLabel, items: valueItems},
            this.getContextMenuRelatedSection(field, value, fieldLabel),
            this.getContextMenuRecordSection(record),
            this.getContextMenuRowActionSection(record),
        ].filter(Boolean);
    },

    getContextMenuSearchItems(name, field, value, cell, fieldLabel) {
        const searchModel = this.contextMenuSearchModel;
        if (!searchModel) {
            return [];
        }
        const items = [];
        const condition = getCondition(name, field, value, cell);
        if (condition) {
            const shown = shorten(condition.label);
            const isEmpty = condition.empty;
            items.push(
                {
                    id: "filter",
                    icon: "filter_alt",
                    label: isEmpty ? _t("Filter on “not set”") : _t("Filter on “%s”", shown),
                    title: condition.label,
                    onSelect: () =>
                        this.addContextMenuFilter(
                            condition.domain,
                            isEmpty
                                ? _t("%s is not set", fieldLabel)
                                : _t("%(field)s = %(value)s", {field: fieldLabel, value: condition.label})
                        ),
                },
                {
                    id: "exclude",
                    icon: "block",
                    label: isEmpty ? _t("Exclude “not set”") : _t("Exclude “%s”", shown),
                    title: condition.label,
                    onSelect: () =>
                        this.addContextMenuFilter(
                            condition.excludeDomain,
                            isEmpty
                                ? _t("%s is set", fieldLabel)
                                : _t("%(field)s ≠ %(value)s", {field: fieldLabel, value: condition.label})
                        ),
                }
            );
        }
        if (this.canContextMenuGroupBy(searchModel, name)) {
            items.push({
                id: "group_by",
                icon: "account_tree",
                label: _t("Group by %s", fieldLabel),
                onSelect: () => searchModel.createNewGroupBy(name),
            });
        }
        return items;
    },

    getContextMenuCopyItems(field, value, cell) {
        const text = this.getContextMenuCellText(field, value, cell);
        if (!text) {
            return [];
        }
        return [
            {
                id: "copy_value",
                icon: "content_copy",
                label: _t("Copy value"),
                onSelect: () => this.copyContextMenuText(text),
            },
        ];
    },

    getContextMenuRelatedSection(field, value, fieldLabel) {
        if (field.type !== "many2one" || !value?.id) {
            return null;
        }
        return {
            title: value.display_name || "",
            items: [
                {
                    id: "open_related",
                    icon: "open_in_browser",
                    label: _t("Open %s", fieldLabel),
                    onSelect: () => this.openContextMenuRelated(field.relation, value.id),
                },
                {
                    id: "copy_name",
                    icon: "label",
                    label: _t("Copy name"),
                    onSelect: () => this.copyContextMenuText(value.display_name || ""),
                },
                {
                    id: "copy_id",
                    icon: "tag",
                    label: _t("Copy ID"),
                    onSelect: () => this.copyContextMenuText(String(value.id)),
                },
            ],
        };
    },

    getContextMenuRecordSection(record) {
        if (this.props.archInfo.noOpen) {
            return null;
        }
        const items = [
            {
                id: "open",
                icon: "folder_open",
                label: _t("Open"),
                onSelect: () => this.props.openRecord(record),
            },
        ];
        if (!this.isX2Many && record.resId) {
            items.push({
                id: "open_new_tab",
                icon: "open_in_new",
                label: _t("Open in new tab"),
                onSelect: () => this.props.openRecord(record, {newWindow: true}),
            });
        }
        return {title: _t("Record"), items};
    },

    /**
     * Duplicate, archive, delete and the bound actions, given by the list controller of this
     * list. A list without one (x2many in a form) gets no section.
     */
    getContextMenuRowActionSection(record) {
        const rowActions = this.env.listContextMenuRowActions;
        if (this.isX2Many || !rowActions || rowActions.list() !== this.props.list) {
            return null;
        }
        const items = rowActions.getItems(record);
        return items.length ? {title: _t("Actions"), items} : null;
    },

    canContextMenuGroupBy(searchModel, fieldName) {
        const field = searchModel.searchViewFields?.[fieldName];
        return Boolean(
            field &&
                fieldName !== "id" &&
                field.groupable &&
                GROUPABLE_TYPES.includes(field.type) &&
                !searchModel.groupBy.some((groupBy) => groupBy.split(":")[0] === fieldName)
        );
    },

    getContextMenuCellText(field, value, cell) {
        const text = (cell.innerText || "").trim();
        if (text) {
            return text;
        }
        if (field.type === "boolean") {
            return value ? _t("Yes") : _t("No");
        }
        return "";
    },

    // ------------------------------------------------------------------------
    // Actions
    // ------------------------------------------------------------------------

    addContextMenuFilter(domain, description) {
        const searchModel = this.contextMenuSearchModel;
        const domainString = JSON.stringify(domain);
        const alreadyActive = searchModel.query.some(({searchItemId}) => {
            const item = searchModel.searchItems[searchItemId];
            return item?.type === "filter" && item.contextMenuDomain === domainString;
        });
        if (alreadyActive) {
            return;
        }
        searchModel.createNewFilters([
            {description: String(description), domain: domainString, contextMenuDomain: domainString},
        ]);
    },

    openContextMenuRelated(resModel, resId) {
        return this.contextMenuAction.doAction({
            type: "ir.actions.act_window",
            res_model: resModel,
            res_id: resId,
            views: [[false, "form"]],
            target: "current",
        });
    },

    async copyContextMenuText(text) {
        try {
            await browser.navigator.clipboard.writeText(text);
            this.notificationService.add(_t("Copied to the clipboard"), {type: "success"});
        } catch {
            this.notificationService.add(_t("The browser did not allow copying to the clipboard."), {
                type: "warning",
            });
        }
    },
});
