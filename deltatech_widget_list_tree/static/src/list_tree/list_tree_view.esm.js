/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {ListTreeController, ListTreeDefaultController} from "./list_tree_controller.esm";
import {ListTreeModel} from "./list_tree_model.esm";
import {ListTreeRenderer} from "./list_tree_renderer.esm";
import {listView} from "@web/views/list/list_view";
import {registry} from "@web/core/registry";

/*
 * Every standard list gets the tree: the tree button shows only on the lists of a hierarchical
 * model, and off it changes nothing. Views with their own `js_class` built before this module
 * (they copy `listView` when they load) keep their own behaviour.
 */
Object.assign(listView, {
    Model: ListTreeModel,
    Renderer: ListTreeRenderer,
    Controller: ListTreeController,
});

export const listTreeView = {
    ...listView,
    Controller: ListTreeDefaultController,
};

registry.category("views").add("list_tree", listTreeView);
