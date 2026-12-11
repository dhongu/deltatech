import {InventoryReportListView} from "@stock/views/list/inventory_report_list_view";
import {ListRenderer} from "@web/views/list/list_renderer";

const COUNTED_FIELD = "inventory_quantity";
// The focus request is valid only right after the keypress.
const FOCUS_REQUEST_TTL = 2000;

/**
 * Physical inventory list: after the counted quantity is entered, Enter/Tab
 * moves to the *Counted* cell of the next row instead of the first editable
 * cell of that row (the scheduled date).
 */
export class InventoryCountListRenderer extends ListRenderer {
    onCellKeydownEditMode(hotkey, cell, group, record) {
        if (["enter", "tab"].includes(hotkey) && cell.getAttribute("name") === COUNTED_FIELD) {
            this.countedFocusRequest = {record, time: Date.now()};
        }
        return super.onCellKeydownEditMode(...arguments);
    }

    focusCell(column, forward = true) {
        const request = this.countedFocusRequest;
        let targetColumn = column;
        if (request) {
            this.countedFocusRequest = null;
            const isFresh = Date.now() - request.time < FOCUS_REQUEST_TTL;
            if (isFresh && this.editedRecord && !this.editedRecord.isNew && this.editedRecord !== request.record) {
                targetColumn = this.columns.find((col) => col.name === COUNTED_FIELD) || column;
                return super.focusCell(targetColumn, true);
            }
        }
        return super.focusCell(targetColumn, forward);
    }
}

InventoryReportListView.Renderer = InventoryCountListRenderer;
