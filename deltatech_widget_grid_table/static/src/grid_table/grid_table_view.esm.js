/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {GridTableController, GridTableDefaultController} from "./grid_table_controller.esm";
import {GridTableModel} from "./grid_table_model.esm";
import {GridTableRenderer} from "./grid_table_renderer.esm";
import {listView} from "@web/views/list/list_view";
import {registry} from "@web/core/registry";

/*
 * Every standard list gets the grid button; off, the list is the standard one. The classes
 * extend the ones the list view has when this file loads, so a list module loaded before
 * keeps its behaviour. Views with their own `js_class` built before this module (they copy
 * `listView` when they load) keep their own behaviour, without the grid.
 */
Object.assign(listView, {
    Model: GridTableModel,
    Renderer: GridTableRenderer,
    Controller: GridTableController,
});

export const gridTableView = {
    ...listView,
    Controller: GridTableDefaultController,
};

registry.category("views").add("grid_table", gridTableView);
