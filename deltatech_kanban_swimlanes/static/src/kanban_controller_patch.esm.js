import {patch} from "@web/core/utils/patch";
import {KanbanController} from "@web/views/kanban/kanban_controller";
import {SearchBar} from "@web/search/search_bar/search_bar";
import {RelationalModel} from "@web/model/relational_model/relational_model";
import {SwimlanePicker, showSwimlanePicker} from "./kanban_swimlanes.esm";

patch(KanbanController.prototype, {
    get modelParams() {
        // A second group-by level becomes the swimlanes
        return {...super.modelParams, maxGroupByDepth: 2, kanbanSwimlanes: true};
    },

    get isSwimlaneMode() {
        const root = this.model.root;
        return Boolean(root.isGrouped && (root.config.groupBy || []).length > 1);
    },

    get canQuickCreate() {
        if (this.model.isReady() && this.isSwimlaneMode) {
            // The first group is a lane, not a column: "New" opens the form instead
            return false;
        }
        return super.canQuickCreate;
    },
});

patch(SearchBar.prototype, {
    get swimlanePicker() {
        return showSwimlanePicker(this.env) ? SwimlanePicker : null;
    },
});

patch(RelationalModel.prototype, {
    setup(params) {
        super.setup(...arguments);
        this.kanbanSwimlanes = Boolean(params.kanbanSwimlanes);
    },

    async _webReadGroup(config, cache) {
        if (this.kanbanSwimlanes && (config.groupBy || []).length > 1) {
            // Ask the server to open the columns inside the lanes too
            const laneConfig = {...config, context: {...config.context, kanban_swimlanes: true}};
            return super._webReadGroup(laneConfig, cache);
        }
        if (this.kanbanSwimlanes && !config.isRoot && (this.root?.config.groupBy || []).length > 1) {
            // A lane being unfolded loads its own columns: in 20 the opening info is sent only
            // on demand, so send it (columns folded by the user stay folded) and open the others
            const laneConfig = {
                ...config,
                sendOpeningInfo: true,
                context: {...config.context, kanban_swimlanes: true},
            };
            return super._webReadGroup(laneConfig, cache);
        }
        return super._webReadGroup(config, cache);
    },
});
