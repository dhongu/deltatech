/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {listView} from "@web/views/list/list_view";

/**
 * Whether the converted (multi-currency) aggregate is the one to show: only when the records
 * are in more than one currency (same rule as `isConvertedAggregateUsed` of Odoo 20).
 */
function isConvertedAggregateUsed(groupData, field, aggregator) {
    if (aggregator === "sum_currency" && field.aggregator === "sum") {
        return (groupData[`${field.currency_field}:array_agg_distinct`] || []).length > 1;
    }
    return true;
}

/** Number of records read by one `web_search_read` call in grid mode. */
export const GRID_TABLE_CHUNK_SIZE = 200;

const AGGREGATABLE = ["integer", "float", "monetary"];

/**
 * The model of the list, with the grid mode: an ungrouped root list read in chunks.
 *
 * In grid mode the root list keeps one chunk of records (`offset` .. `offset + limit`), the
 * exact number of records of the search (no count limit) and the totals of the summed columns
 * over the whole search. The renderer moves the chunk with `list.load({offset})` while the
 * user scrolls. Off, the model is the standard one.
 *
 * It extends the model the list view has when this file loads, so that a list module loaded
 * before (e.g. `deltatech_widget_list_tree`) keeps working when grid mode is off.
 */
export function makeGridTableModel(BaseModel) {
    const BaseRecordList = BaseModel.DynamicRecordList;

    class GridRecordList extends BaseRecordList {
        setup() {
            /**
             * The selected records of the previous chunks, by id: they stay selected (and
             * part of `selection`) when the chunk moves.
             * @type {Map<number, Object>}
             */
            this.gridKeptSelection = new Map();
            super.setup(...arguments);
        }

        get isGridTable() {
            return Boolean(this.config.isRoot && this.model.gridTable.active);
        }

        get selection() {
            const selection = super.selection;
            if (!this.isGridTable || !this.gridKeptSelection?.size) {
                return selection;
            }
            // One record per id: the ones of the chunk first, then the kept ones.
            const seen = new Set(selection.map((r) => r.resId));
            for (const record of this.records) {
                seen.add(record.resId);
            }
            for (const [resId, record] of this.gridKeptSelection) {
                if (!seen.has(resId) && record.selected) {
                    seen.add(resId);
                    selection.push(record);
                }
            }
            return selection;
        }

        _setData(data) {
            const kept = this.gridKeptSelection;
            if (kept && this.records?.length && this.model.gridTable.active && this.config.isRoot) {
                for (const record of this.records) {
                    if (record.resId && record.selected) {
                        kept.set(record.resId, record);
                    } else {
                        kept.delete(record.resId);
                    }
                }
            }
            super._setData(data);
            if (kept?.size) {
                for (const record of this.records) {
                    const previous = kept.get(record.resId);
                    if (previous) {
                        if (previous.selected) {
                            record.selected = true;
                            kept.set(record.resId, record);
                        } else {
                            kept.delete(record.resId);
                        }
                    }
                }
            }
        }

        /**
         * The header checkbox, as in Odoo 19: when every row of the chunk is selected it clears
         * the selection (also the records kept from other chunks), else it selects the chunk.
         */
        async _toggleSelection() {
            if (!this.isGridTable) {
                return super._toggleSelection(...arguments);
            }
            if (this.records.length && this.records.every((record) => record.selected)) {
                for (const record of this.selection) {
                    record._toggleSelection(false);
                }
                this.gridKeptSelection.clear();
                this._selectDomain(false);
            } else {
                for (const record of this.records) {
                    record._toggleSelection(true);
                }
            }
        }

        addNewRecord(atFirstPosition) {
            // In grid mode the end of the chunk is not the end of the list: a new row goes on top.
            return super.addNewRecord(this.isGridTable ? true : atFirstPosition);
        }
    }

    return class GridTableModel extends BaseModel {
        static DynamicRecordList = GridRecordList;

        setup(params, services) {
            super.setup(params, services);
            this.gridTable = {
                // Set by the controller
                enabled: false,
                aggregateColumns: [],
                // State
                active: false,
                totals: null,
                totalsKey: null,
                // True while the renderer moves the chunk: the totals stay as they are.
                movingChunk: false,
                chunkSize: GRID_TABLE_CHUNK_SIZE,
                frozenColumns: 0,
                preference: null,
                // Set by the renderer
                applyFrozenColumns: null,
            };
        }

        isGridTableLoad(config) {
            return Boolean(
                this.gridTable.enabled &&
                    config.isRoot &&
                    !config.groupBy?.length &&
                    !config.resIds &&
                    !this.useSampleModel &&
                    !this.orm.isSample
            );
        }

        async _loadData(config, cache) {
            if (!config.isRoot) {
                return super._loadData(config, cache);
            }
            if (this.gridTable.preference) {
                // The controller reads the user's preference (grid on/off) before the first load.
                await this.gridTable.preference;
            }
            const active = this.isGridTableLoad(config);
            this.gridTable.active = active;
            if (!active) {
                // Back to the standard list (CA10): the page size and the count limit it had.
                if (this.gridTable.standardLimits && config.countLimit === Number.MAX_SAFE_INTEGER) {
                    Object.assign(config, this.gridTable.standardLimits);
                    // Only once, when leaving the grid: an exact count asked later stays exact.
                    this.gridTable.standardLimits = null;
                }
                return super._loadData(config, cache);
            }
            if (config.countLimit !== Number.MAX_SAFE_INTEGER) {
                this.gridTable.standardLimits = {limit: config.limit, countLimit: config.countLimit};
            }
            config.limit = this.gridTable.chunkSize;
            config.countLimit = Number.MAX_SAFE_INTEGER;
            const totalsKey = JSON.stringify([config.resModel, config.domain, config.context?.lang]);
            const keepTotals =
                this.gridTable.movingChunk && this.gridTable.totalsKey === totalsKey && this.gridTable.totals;
            const [data] = await Promise.all([
                super._loadData(config, cache),
                keepTotals ? Promise.resolve() : this._loadGridTableTotals(config, totalsKey),
            ]);
            return data;
        }

        /**
         * Totals of the aggregated columns over the whole search, with the function of the
         * column (`sum`, `avg`, `min`, `max`) and, for amounts, the currencies of the records.
         *
         * @param {Object} config
         * @param {String} totalsKey
         */
        async _loadGridTableTotals(config, totalsKey) {
            const columns = this.gridTable.aggregateColumns.filter((col) => {
                const field = config.fields[col.name];
                return field?.store && AGGREGATABLE.includes(field.type);
            });
            if (!columns.length) {
                this.gridTable.totals = {};
                this.gridTable.totalsKey = totalsKey;
                return;
            }
            const specs = new Set();
            for (const {name, func} of columns) {
                const field = config.fields[name];
                specs.add(`${name}:${func}`);
                if (field.currency_field && config.fields[field.currency_field]) {
                    specs.add(`${field.currency_field}:array_agg_distinct`);
                    if (func === "sum" && field.aggregator === "sum") {
                        specs.add(`${name}:sum_currency`);
                    }
                }
            }
            const groups = await this.orm.formattedReadGroup(config.resModel, config.domain, [], [...specs], {
                context: config.context,
            });
            const row = groups[0] || {};
            const totals = {};
            for (const {name, func} of columns) {
                const field = config.fields[name];
                let value = row[`${name}:${func}`];
                if (`${name}:sum_currency` in row && isConvertedAggregateUsed(row, field, "sum_currency")) {
                    value = row[`${name}:sum_currency`];
                }
                totals[name] = value ?? 0;
                if (field.currency_field && `${field.currency_field}:array_agg_distinct` in row) {
                    totals[field.currency_field] = row[`${field.currency_field}:array_agg_distinct`] || [];
                }
            }
            this.gridTable.totals = totals;
            this.gridTable.totalsKey = totalsKey;
        }

        /** Reads the totals again (after a record of the list was saved). */
        async reloadGridTableTotals() {
            const root = this.root;
            if (!this.gridTable.active || !root?.config) {
                return;
            }
            await this._loadGridTableTotals(root.config, this.gridTable.totalsKey);
        }
    };
}

export const GridTableModel = makeGridTableModel(listView.Model);
