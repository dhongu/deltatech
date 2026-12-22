/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {onMounted, onPatched, onWillUnmount, useEffect, useExternalListener, useState} from "@odoo/owl";
import {listView} from "@web/views/list/list_view";
import {useThrottleForAnimation} from "@web/core/utils/timing";

/** Row height used before the first row is measured, in pixels. */
export const GRID_TABLE_DEFAULT_ROW_HEIGHT = 33;
/** Most rows drawn above or below the visible area. */
export const GRID_TABLE_MAX_BUFFER_ROWS = 40;
/** Wait after the last scroll event before moving the chunk, in milliseconds. */
export const GRID_TABLE_LOAD_DELAY = 60;

/**
 * Indices of the rows to draw for fixed-height rows: the visible rows plus one screen above
 * and below (the buffer rule of `useVirtualGrid`, capped), clamped to the list.
 *
 * @param {Number} count number of rows of the list
 * @param {Number} rowHeight height of one row, in pixels
 * @param {Number} scrollTop scroll position of the rows area, in pixels
 * @param {Number} viewport height of the visible area, in pixels
 * @returns {{first: Number, last: Number}} last < first when there is nothing to draw
 */
export function computeGridRange(count, rowHeight, scrollTop, viewport) {
    if (!count) {
        return {first: 0, last: -1};
    }
    const height = Math.max(rowHeight, 1);
    const visibleRows = Math.ceil(Math.max(viewport, height) / height);
    const buffer = Math.min(visibleRows, GRID_TABLE_MAX_BUFFER_ROWS);
    const top = Math.floor(Math.max(scrollTop, 0) / height);
    const first = Math.max(0, Math.min(top - buffer, count - 1));
    const last = Math.min(count - 1, top + visibleRows + buffer);
    return {first, last};
}

/**
 * Offset of the chunk to load so that the rows `first`..`last` are inside it, centred on them.
 *
 * @param {Number} first
 * @param {Number} last
 * @param {Number} count
 * @param {Number} chunkSize
 * @returns {Number}
 */
export function computeChunkOffset(first, last, count, chunkSize) {
    const middle = Math.floor((first + last) / 2);
    const offset = Math.max(0, middle - Math.floor(chunkSize / 2));
    return Math.max(0, Math.min(offset, count - chunkSize));
}

/**
 * The list renderer with the grid mode: on an ungrouped root list it draws only the rows near
 * the visible area, between two spacer rows that give the table the height of the whole list,
 * and asks the model for the chunk of records of the rows to draw. It also pins the first
 * columns to the left (also when grid mode is off or the list is grouped) and shows the totals
 * of the whole search in the footer.
 */
export function makeGridTableRenderer(BaseRenderer) {
    return class GridTableRenderer extends BaseRenderer {
        static rowsTemplate = "deltatech_widget_grid_table.Rows";

        setup() {
            super.setup();
            this.gridState = useState({
                scrollTop: 0,
                viewport: 0,
                rowHeight: GRID_TABLE_DEFAULT_ROW_HEIGHT,
            });
            this.gridLoading = false;
            this.gridPending = false;
            this.gridTimer = null;
            this.gridListKey = null;
            const onScroll = useThrottleForAnimation(() => this.onGridScroll());
            useEffect(
                (el) => {
                    if (!el) {
                        return;
                    }
                    el.addEventListener("scroll", onScroll);
                    return () => el.removeEventListener("scroll", onScroll);
                },
                () => [this.rootRef.el]
            );
            useExternalListener(
                window,
                "resize",
                useThrottleForAnimation(() => {
                    this.updateGridViewport();
                    this.applyFrozenColumns();
                })
            );
            onMounted(() => {
                if (this.gridTable) {
                    this.gridTable.applyFrozenColumns = () => this.applyFrozenColumns();
                }
                this.updateGridViewport();
                this.afterGridRender();
            });
            onPatched(() => this.afterGridRender());
            // The left offsets of the frozen cells follow the widths of the columns.
            this.frozenObserver = new ResizeObserver(() => this.updateFrozenOffsets());
            onWillUnmount(() => {
                clearTimeout(this.gridTimer);
                this.frozenObserver.disconnect();
            });
        }

        get gridTable() {
            return this.props.list.model.gridTable;
        }

        get isGridTableActive() {
            const list = this.props.list;
            return Boolean(this.gridTable?.active && !list.isGrouped && list.config?.isRoot);
        }

        /**
         * @param {Object} list the list of the rows template (the root list or a group's list)
         */
        isGridTableList(list) {
            return this.isGridTableActive && list === this.props.list;
        }

        get gridRange() {
            const list = this.props.list;
            const {rowHeight, scrollTop, viewport} = this.gridState;
            return computeGridRange(list.count, rowHeight, scrollTop - this.gridHeaderHeight(), viewport);
        }

        gridHeaderHeight() {
            const thead = this.tableRef?.el?.querySelector("thead");
            return thead ? thead.offsetHeight : 0;
        }

        /** The rows to draw: a record of the loaded chunk, or a placeholder while it loads. */
        get gridRows() {
            const list = this.props.list;
            const {first, last} = this.gridRange;
            const rows = [];
            const offset = list.offset || 0;
            const records = list.records;
            // New records (inline creation) are at the start of the chunk, before position 0.
            const extra = records.filter((r) => !r.resId).length;
            for (let index = first; index <= last + extra; index++) {
                const record = records[index - offset];
                if (record) {
                    rows.push({key: record.id, record, index});
                } else if (index <= last) {
                    rows.push({key: `grid_placeholder_${index}`, record: null, index});
                }
            }
            this.gridIndexes = new Map(rows.filter((row) => row.record).map((row) => [row.record, row.index]));
            return rows;
        }

        get gridTopSpace() {
            return this.gridRange.first * this.gridState.rowHeight;
        }

        get gridBottomSpace() {
            const {last} = this.gridRange;
            const count = this.props.list.count;
            return Math.max(0, count - last - 1) * this.gridState.rowHeight;
        }

        getRowClass(record) {
            let classNames = super.getRowClass(record);
            if (this.isGridTableActive && this.gridIndexes?.get(record) % 2 === 1) {
                classNames = `${classNames} o_grid_table_odd`;
            }
            return classNames;
        }

        get getEmptyRowIds() {
            return this.isGridTableActive ? [] : super.getEmptyRowIds;
        }

        // ---------------------------------------------------------------------------------
        // Scrolling and chunks
        // ---------------------------------------------------------------------------------

        updateGridViewport() {
            const el = this.rootRef?.el;
            if (el) {
                this.gridState.viewport = el.clientHeight;
                this.gridState.scrollTop = el.scrollTop;
            }
        }

        onGridScroll() {
            if (!this.isGridTableActive) {
                return;
            }
            this.updateGridViewport();
            clearTimeout(this.gridTimer);
            this.gridTimer = setTimeout(() => this.ensureGridChunk(), GRID_TABLE_LOAD_DELAY);
        }

        afterGridRender() {
            const list = this.props.list;
            const key = this.isGridTableActive ? JSON.stringify([list.id, list.domain, list.orderBy]) : null;
            if (key && key !== this.gridListKey) {
                const el = this.rootRef?.el;
                if (this.gridListKey !== null && el && el.scrollTop) {
                    // New search or new sort: back to the top of the list.
                    el.scrollTop = 0;
                }
                this.gridListKey = key;
                this.updateGridViewport();
            } else if (!key) {
                this.gridListKey = null;
            }
            if (this.isGridTableActive) {
                this.updateGridRowHeight();
                clearTimeout(this.gridTimer);
                this.gridTimer = setTimeout(() => this.ensureGridChunk(), GRID_TABLE_LOAD_DELAY);
            }
            this.applyFrozenColumns();
        }

        /** Measures the height of a row: all the rows of the grid get this height. */
        updateGridRowHeight() {
            const table = this.tableRef?.el;
            const row = table?.querySelector("tbody > tr.o_data_row:not(.o_selected_row)");
            const height = row?.offsetHeight;
            if (height && Math.abs(height - this.gridState.rowHeight) > 0.5) {
                this.gridState.rowHeight = height;
            }
            table?.style.setProperty("--o-grid-table-row-height", `${this.gridState.rowHeight}px`);
        }

        /** Loads the chunk of records of the rows to draw, if it is not the loaded one. */
        async ensureGridChunk() {
            if (!this.isGridTableActive) {
                return;
            }
            if (this.gridLoading) {
                this.gridPending = true;
                return;
            }
            const list = this.props.list;
            const {first, last} = this.gridRange;
            if (last < first) {
                return;
            }
            const start = list.offset || 0;
            const end = start + list.records.filter((r) => r.resId).length - 1;
            if (first >= start && last <= end) {
                return;
            }
            const offset = computeChunkOffset(first, last, list.count, this.gridTable.chunkSize);
            if (offset === start && end >= Math.min(list.count - 1, start + this.gridTable.chunkSize - 1)) {
                return;
            }
            this.gridLoading = true;
            try {
                if (list.editedRecord && !(await list.leaveEditMode())) {
                    // The row being edited cannot be saved: go back to it.
                    this.scrollToGridRow(list.offset + list.records.indexOf(list.editedRecord));
                    return;
                }
                this.gridTable.movingChunk = true;
                try {
                    await list.load({offset});
                } finally {
                    this.gridTable.movingChunk = false;
                }
            } finally {
                this.gridLoading = false;
            }
            if (this.gridPending) {
                this.gridPending = false;
                this.ensureGridChunk();
            }
        }

        /** @param {Number} index position of the row in the list */
        scrollToGridRow(index) {
            const el = this.rootRef?.el;
            if (el && index >= 0) {
                el.scrollTop = index * this.gridState.rowHeight;
                this.updateGridViewport();
            }
        }

        // ---------------------------------------------------------------------------------
        // Frozen columns
        // ---------------------------------------------------------------------------------

        get frozenColumnsCount() {
            return this.gridTable?.frozenColumns || 0;
        }

        /**
         * Pins the selector column and the first N columns to the left: the table gets the class
         * of the number of pinned cells and the left offset of each of them.
         */
        applyFrozenColumns() {
            const table = this.tableRef?.el;
            if (!table) {
                return;
            }
            for (const cls of [...table.classList]) {
                if (cls.startsWith("o_grid_table_frozen")) {
                    table.classList.remove(cls);
                }
            }
            this.frozenObserver.disconnect();
            this.frozenCells = [];
            const frozen = this.frozenColumnsCount;
            if (!frozen) {
                return;
            }
            const headerCells = [...(table.querySelector("thead > tr")?.children || [])];
            const cells = Math.min(headerCells.length - 1, frozen + (this.hasSelectors ? 1 : 0));
            if (cells < 1) {
                return;
            }
            this.frozenCells = headerCells.slice(0, cells);
            this.updateFrozenOffsets();
            for (const cell of this.frozenCells) {
                this.frozenObserver.observe(cell);
            }
            table.classList.add("o_grid_table_frozen", `o_grid_table_frozen_${cells}`);
        }

        updateFrozenOffsets() {
            const table = this.tableRef?.el;
            if (!table || !this.frozenCells?.length) {
                return;
            }
            let left = 0;
            this.frozenCells.forEach((cell, i) => {
                table.style.setProperty(`--o-grid-table-left-${i + 1}`, `${left}px`);
                left += cell.getBoundingClientRect().width;
            });
        }

        // ---------------------------------------------------------------------------------
        // Totals
        // ---------------------------------------------------------------------------------

        /**
         * In grid mode, without a selection (or with the whole domain selected), the footer
         * shows the totals of the whole search read by the model, computed by the standard code
         * as if they were the aggregates of a single group.
         */
        computeAggregates() {
            const list = this.props.list;
            const totals = this.gridTable?.totals;
            const useTotals = this.isGridTableActive && totals && (list.isDomainSelected || !list.selection.length);
            if (!useTotals) {
                return super.computeAggregates();
            }
            const totalsList = Object.create(list, {
                isGrouped: {value: true},
                groups: {value: [{aggregates: totals}]},
                selection: {value: []},
            });
            const props = this.props;
            this.props = Object.assign(Object.create(Object.getPrototypeOf(props)), props, {list: totalsList});
            try {
                return super.computeAggregates();
            } finally {
                this.props = props;
            }
        }
    };
}

export const GridTableRenderer = makeGridTableRenderer(listView.Renderer);
