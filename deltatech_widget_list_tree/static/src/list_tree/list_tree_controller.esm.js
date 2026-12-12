/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {ListController} from "@web/views/list/list_controller";
import {ListTreeRenderer} from "./list_tree_renderer.esm";
import {useState} from "@odoo/owl";

const AGGREGATABLE = ["integer", "float", "monetary"];
const STORAGE_PREFIX = "deltatech_widget_list_tree:";

/**
 * The name of the parent field of the list's model, or false when the model has none.
 *
 * The field named in the action context with `list_tree_parent_field`; else `parent_id`
 * when it is a many2one to the same model; else, on a model with a `parent_path` (a
 * `_parent_store` hierarchy), its only many2one to the same model, like `location_id` of
 * the stock locations.
 *
 * @param {Object} fields
 * @param {String} resModel
 * @param {Object} context
 * @returns {String|false}
 */
export function getListTreeParentField(fields, resModel, context) {
    const isParent = (name) => fields[name]?.type === "many2one" && fields[name].relation === resModel;
    const wanted = context?.list_tree_parent_field;
    if (wanted) {
        return isParent(wanted) ? wanted : false;
    }
    if (isParent("parent_id")) {
        return "parent_id";
    }
    if (fields.parent_path) {
        const candidates = Object.keys(fields).filter(isParent);
        if (candidates.length === 1) {
            return candidates[0];
        }
    }
    return false;
}

function readStoredChoice(key) {
    try {
        const value = window.localStorage.getItem(key);
        return value === null ? null : value === "1";
    } catch {
        return null;
    }
}

function writeStoredChoice(key, value) {
    try {
        window.localStorage.setItem(key, value ? "1" : "0");
    } catch {
        // The choice is a convenience: without storage the list starts flat.
    }
}

/**
 * The list controller with the “Tree” button. The button shows on the lists of a
 * hierarchical model; the choice is remembered per model in the browser. A list view whose
 * arch has `js_class="list_tree"` starts as a tree.
 */
export class ListTreeController extends ListController {
    static listTreeDefault = false;

    setup() {
        super.setup();
        const fields = this.props.fields;
        // A view with its own renderer (a js_class of another module) cannot draw the tree.
        const Renderer = this.props.Renderer;
        const canDraw = Renderer === ListTreeRenderer || Renderer?.prototype instanceof ListTreeRenderer;
        this.listTreeParentField = canDraw && getListTreeParentField(fields, this.props.resModel, this.props.context);
        const mode = this.constructor.listTreeDefault ? "tree" : "list";
        this.listTreeStorageKey = `${STORAGE_PREFIX}${this.props.resModel}:${mode}`;
        const stored = readStoredChoice(this.listTreeStorageKey);
        const on = Boolean(this.listTreeParentField) && (stored === null ? this.constructor.listTreeDefault : stored);
        this.listTreeState = useState({on});

        const tree = this.model.listTree;
        if (tree) {
            tree.enabled = on;
            tree.parentField = this.listTreeParentField;
            tree.sumFields = this.archInfo.columns
                .filter(
                    (col) =>
                        col.type === "field" &&
                        col.attrs?.sum &&
                        fields[col.name]?.store &&
                        AGGREGATABLE.includes(fields[col.name].type)
                )
                .map((col) => col.name);
            tree.hasFacets = () => (this.env.searchModel?.facets || []).some((facet) => facet.type !== "groupBy");
        }
    }

    get listTreeAvailable() {
        return Boolean(this.listTreeParentField && this.model.listTree);
    }

    async setListTree(on) {
        if (this.listTreeState.on === on) {
            return;
        }
        this.listTreeState.on = on;
        this.model.listTree.enabled = on;
        writeStoredChoice(this.listTreeStorageKey, on);
        await this.model.root.load({offset: 0});
    }
}

export class ListTreeDefaultController extends ListTreeController {
    static listTreeDefault = true;
}
