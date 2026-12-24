import {deserializeDateTime} from "@web/core/l10n/dates";
import {proxy} from "@odoo/owl";
import {registry} from "@web/core/registry";

const MODEL = "deltatech.recent.record";
// Records skimmed with the pager do not enter the history
const VISIT_DELAY = 700;

export const recentRecordsService = {
    dependencies: ["action", "orm"],
    start(env, {action, orm}) {
        const state = proxy({records: [], current: null});
        let pending = null;

        const keyOf = (resModel, resId) => `${resModel},${resId}`;

        async function saveVisit() {
            if (!pending) {
                return;
            }
            const {timer, resModel, resId} = pending;
            clearTimeout(timer);
            pending = null;
            try {
                await orm.silent.call(MODEL, "record_visit", [resModel, resId]);
            } catch {
                // Remembering a visit must never disturb the work on the record
            }
        }

        function visit(resModel, resId) {
            if (pending) {
                clearTimeout(pending.timer);
            }
            state.current = keyOf(resModel, resId);
            pending = {resModel, resId, timer: setTimeout(saveVisit, VISIT_DELAY)};
        }

        function leave(resModel, resId) {
            // The next form may already be on screen: only forget our own record
            if (state.current !== keyOf(resModel, resId)) {
                return;
            }
            state.current = null;
            if (pending) {
                clearTimeout(pending.timer);
                pending = null;
            }
        }

        async function load() {
            await saveVisit();
            const records = await orm.silent.call(MODEL, "get_recent", []);
            state.records = records.map((record) => ({
                ...record,
                key: keyOf(record.res_model, record.res_id),
                lastVisit: deserializeDateTime(record.last_visit),
            }));
            return state.records;
        }

        async function open(record, newWindow = false) {
            const formAction = await orm.call(record.res_model, "get_record_default_action", [[record.res_id]]);
            return action.doAction(formAction, {clearBreadcrumbs: true, newWindow});
        }

        async function togglePin(record) {
            await orm.call(MODEL, "toggle_pin", [[record.id]]);
            await load();
        }

        async function clear() {
            await orm.call(MODEL, "clear_history", []);
            await load();
        }

        return {state, visit, leave, load, open, togglePin, clear};
    },
};

registry.category("services").add("recent_records", recentRecordsService);
