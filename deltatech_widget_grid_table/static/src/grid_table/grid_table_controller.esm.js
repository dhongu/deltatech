/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {Dropdown} from "@web/core/dropdown/dropdown";
import {DropdownItem} from "@web/core/dropdown/dropdown_item";
import {listView} from "@web/views/list/list_view";
import {proxy} from "@odoo/owl";
import {render} from "@web/owl2/utils";
import {usePager} from "@web/search/pager_hook";

export const GRID_TABLE_PREFERENCE_MODEL = "deltatech.grid.table.preference";
export const GRID_TABLE_MAX_FROZEN_COLUMNS = 5;

/**
 * The list controller with the “Grid” button: turns the grid mode on and off and chooses the
 * number of frozen columns. Both are saved on the server for the user and the view. A list view
 * whose arch has `js_class="grid_table"` starts in grid mode when the user has no preference.
 */
export function makeGridTableController(BaseController) {
    return class GridTableController extends BaseController {
        static components = {...BaseController.components, Dropdown, DropdownItem};
        static gridTableDefault = false;

        setup() {
            super.setup();
            this.gridTableState = proxy({on: false, frozenColumns: 0, available: false});
            const gridTable = this.model.gridTable;
            if (!gridTable) {
                return;
            }
            // A view with its own renderer (a js_class of another module) cannot draw the grid.
            const Renderer = this.props.Renderer;
            this.gridTableState.available = Boolean(Renderer?.prototype?.ensureGridChunk);
            const fields = this.props.fields;
            gridTable.aggregateColumns = this.archInfo.columns
                .filter((col) => col.type === "field" && fields[col.name])
                .map((col) => {
                    const {attrs} = col;
                    const func =
                        (attrs.sum && "sum") || (attrs.avg && "avg") || (attrs.max && "max") || (attrs.min && "min");
                    return func ? {name: col.name, func} : null;
                })
                .filter(Boolean);
            this.gridTableViewKey = `${this.props.resModel},${this.props.viewId || this.env.config?.viewId || 0}`;
            // The model waits for the preference before its first load.
            gridTable.preference = this.gridTableState.available ? this.loadGridTablePreference() : Promise.resolve();

            usePager(() => {
                if (!this.isGridTableOn) {
                    return this.standardPagerProps();
                }
                const {count} = this.model.root;
                // The whole list is on the page: the pager shows the count, without navigation.
                // (the pager keeps the keys of its previous props: every key is given)
                return {
                    offset: 0,
                    limit: Math.max(count, 1),
                    total: count,
                    onUpdate: () => null,
                    isEditable: false,
                    updateTotal: undefined,
                };
            });
        }

        get isGridTableOn() {
            return Boolean(this.model.gridTable?.active && !this.model.root?.isGrouped && !this.model.useSampleModel);
        }

        get gridTableFrozenChoices() {
            return Array.from({length: GRID_TABLE_MAX_FROZEN_COLUMNS + 1}, (_, i) => i);
        }

        /** Same props as the standard pager of the list (`ListController.setup`). */
        standardPagerProps() {
            if (this.model.useSampleModel) {
                return;
            }
            const {count, hasLimitedCount, isGrouped, limit, offset} = this.model.root;
            return {
                offset,
                limit,
                total: count,
                onUpdate: async (page, hasNavigated) => {
                    if (this.editedRecord) {
                        if (!(await this.editedRecord.save())) {
                            return;
                        }
                    }
                    await this.model.root.load({limit: page.limit, offset: page.offset});
                    if (hasNavigated) {
                        this.onPageChange();
                    }
                },
                updateTotal: !isGrouped && hasLimitedCount ? () => this.model.root.fetchCount() : undefined,
                isEditable: true,
            };
        }

        async loadGridTablePreference() {
            let pref = false;
            try {
                pref = await this.orm.call(GRID_TABLE_PREFERENCE_MODEL, "get_grid_preference", [this.gridTableViewKey]);
            } catch {
                // Without the preference the list starts with the default of the view.
                pref = false;
            }
            const on = pref ? pref.grid_enabled : this.constructor.gridTableDefault;
            this.applyGridTableState(on, pref ? pref.frozen_columns : 0);
        }

        applyGridTableState(on, frozenColumns) {
            this.gridTableState.on = on;
            this.gridTableState.frozenColumns = frozenColumns;
            this.model.gridTable.enabled = on;
            this.model.gridTable.frozenColumns = frozenColumns;
        }

        saveGridTablePreference(values) {
            return this.orm.call(GRID_TABLE_PREFERENCE_MODEL, "set_grid_preference", [this.gridTableViewKey, values]);
        }

        get gridTableRendererEl() {
            return this.rootRef?.()?.querySelector(".o_list_renderer");
        }

        async setGridTable(on) {
            if (this.gridTableState.on === on) {
                return;
            }
            const root = this.model.root;
            if (root.editedRecord && !(await root.leaveEditMode())) {
                return;
            }
            this.applyGridTableState(on, this.gridTableState.frozenColumns);
            const renderer = this.gridTableRendererEl;
            if (renderer) {
                renderer.scrollTop = 0;
            }
            await Promise.all([
                this.saveGridTablePreference({grid_enabled: on}),
                // Grid off: back to the first page of the standard size.
                root.load({offset: 0, limit: on ? undefined : this.model.initialLimit}),
            ]);
        }

        async setGridTableFrozenColumns(count) {
            this.applyGridTableState(this.gridTableState.on, count);
            this.model.gridTable.applyFrozenColumns?.();
            await this.saveGridTablePreference({frozen_columns: count});
        }

        async onRecordSaved(record) {
            await super.onRecordSaved(record);
            if (this.isGridTableOn) {
                await this.model.reloadGridTableTotals();
                render(this, true);
            }
        }

        async createRecord(params = {}) {
            const root = this.model.root;
            if (this.isGridTableOn && this.editable && !params.group) {
                const renderer = this.gridTableRendererEl;
                if (renderer) {
                    renderer.scrollTop = 0;
                }
                if (root.offset) {
                    if (root.editedRecord && !(await root.leaveEditMode())) {
                        return;
                    }
                    this.model.gridTable.movingChunk = true;
                    try {
                        await root.load({offset: 0});
                    } finally {
                        this.model.gridTable.movingChunk = false;
                    }
                }
            }
            return super.createRecord(...arguments);
        }
    };
}

export const GridTableController = makeGridTableController(listView.Controller);

export class GridTableDefaultController extends GridTableController {
    static gridTableDefault = true;
}
