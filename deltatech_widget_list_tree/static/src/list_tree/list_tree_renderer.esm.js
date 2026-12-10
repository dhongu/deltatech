/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {ListRenderer} from "@web/views/list/list_renderer";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";

const formatters = registry.category("formatters");

/**
 * The list renderer, with the arrow and the indentation of the tree in the first column,
 * the muted ancestors of a search and the subtree totals on the nodes with children.
 */
export class ListTreeRenderer extends ListRenderer {
    static recordRowTemplate = "deltatech_widget_list_tree.ListRenderer.RecordRow";

    get listTree() {
        return this.props.list.model.listTree;
    }

    get isListTreeActive() {
        const tree = this.listTree;
        return Boolean(tree?.active && !this.props.list.isGrouped);
    }

    listTreeInfo(record) {
        return this.listTree.info[record.resId] || {depth: 0, childCount: 0, expanded: false};
    }

    isListTreeColumn(column) {
        if (!this.isListTreeActive) {
            return false;
        }
        const first = this.columns.find((col) => col.type === "field");
        return Boolean(first && first.id === column.id);
    }

    listTreeIndent(record) {
        return `padding-inline-start: ${this.listTreeInfo(record).depth * 1.25}rem;`;
    }

    getRowClass(record) {
        let classNames = super.getRowClass(record);
        if (this.isListTreeActive) {
            const info = this.listTreeInfo(record);
            classNames = `${classNames} o_list_tree_row o_list_tree_depth_${info.depth}`;
            if (this.listTree.muted.has(record.resId)) {
                classNames = `${classNames} o_list_tree_muted text-muted`;
            }
        }
        return classNames;
    }

    /**
     * The formatted total of the subtree of a node, for a summed column, else undefined.
     */
    listTreeSubtotal(column, record) {
        if (!this.isListTreeActive || column.type !== "field" || record.isInEdition) {
            return undefined;
        }
        const values = this.listTree.subtotals[record.resId];
        if (!values || !(column.name in values)) {
            return undefined;
        }
        const field = this.props.list.fields[column.name];
        const formatter = formatters.get(column.widget, false) || formatters.get(field.type, false);
        if (!formatter) {
            return String(values[column.name]);
        }
        const options = (formatter.extractOptions && formatter.extractOptions(column)) || {};
        const formatOptions = {...options, field, escape: false};
        if (column.attrs?.digits) {
            formatOptions.digits = JSON.parse(column.attrs.digits);
        }
        if (field.type === "monetary" || column.widget === "monetary") {
            const currencyField = this.getCurrencyField(column);
            const currency = record.data[currencyField];
            if (currency) {
                formatOptions.currencyId = currency.id;
            }
        }
        return formatter(values[column.name], formatOptions);
    }

    listTreeToggleTitle(info) {
        return info.expanded ? _t("Collapse") : _t("Expand");
    }

    async onListTreeToggle(record) {
        this.props.list.model.toggleListTreeNode(record.resId);
        await this.props.list.load();
    }
}
