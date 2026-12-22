import {Component, t, useProps} from "@odoo/owl";
import {registry} from "@web/core/registry";
import {useBus} from "@web/core/utils/hooks";
import {_t} from "@web/core/l10n/translation";
import {Dropdown} from "@web/core/dropdown/dropdown";
import {DropdownItem} from "@web/core/dropdown/dropdown_item";
import {formatFloat} from "@web/core/utils/numbers";
import {render} from "@web/owl2/utils";

const LANE_FIELD_TYPES = ["many2one", "selection"];
const AVATAR_MODELS = ["res.users", "res.partner", "hr.employee"];
const LANE_COLORS = ["#5b6cff", "#2ec4b6", "#f4a259", "#8b5cf6", "#e5534b", "#3fb6e8", "#22b07d", "#d65db1"];

/**
 * One swimlane per group of the first group-by level; inside each swimlane the standard
 * kanban renderer draws the columns of the second level.
 */
export class KanbanSwimlanes extends Component {
    static template = "deltatech_kanban_swimlanes.Board";
    props = useProps({
        list: t.object(),
        Renderer: t.function(),
        rendererProps: t.object(),
        sumField: t.or([t.object(), t.boolean()]).optional(),
    });

    get laneField() {
        return this.props.list.groupByField;
    }

    laneName(lane) {
        return lane.displayName || _t("None");
    }

    laneColor(index) {
        return LANE_COLORS[index % LANE_COLORS.length];
    }

    laneInitial(lane) {
        return (this.laneName(lane) || "?").trim().charAt(0).toUpperCase();
    }

    laneAvatar(lane) {
        const field = this.laneField;
        if (field.type === "many2one" && AVATAR_MODELS.includes(field.relation) && lane.value) {
            return `/web/image/${field.relation}/${lane.value}/avatar_128`;
        }
        return false;
    }

    laneTotal(lane) {
        const sumField = this.props.sumField;
        if (!sumField || !lane.aggregates) {
            return false;
        }
        const value = lane.aggregates[sumField.name];
        return value ? formatFloat(value, {humanReadable: true, decimals: 1}) : false;
    }

    rendererPropsFor(lane) {
        return {...this.props.rendererProps, list: lane.list};
    }

    async toggleLane(lane) {
        await lane.toggle();
    }
}

/**
 * Control panel button that picks the swimlane field of a grouped kanban. It reads and writes
 * the group-by of the search model only, so it works in every kanban of every app.
 */
export class SwimlanePicker extends Component {
    static template = "deltatech_kanban_swimlanes.Picker";
    static components = {Dropdown, DropdownItem};

    setup() {
        useBus(this.env.searchModel, "update", () => render(this));
    }

    get groupBy() {
        return this.env.searchModel.groupBy;
    }

    get columnGroupBy() {
        return this.groupBy.length > 1 ? this.groupBy[1] : this.groupBy[0];
    }

    get laneFieldName() {
        return this.groupBy.length > 1 ? this.groupBy[0].split(":")[0] : false;
    }

    get options() {
        const searchModel = this.env.searchModel;
        const fields = searchModel.searchViewFields || {};
        const column = this.columnGroupBy && this.columnGroupBy.split(":")[0];
        const options = [];
        const seen = new Set();
        for (const item of searchModel.getSearchItems((searchItem) => searchItem.type === "groupBy")) {
            const field = fields[item.fieldName];
            if (
                !field ||
                !LANE_FIELD_TYPES.includes(field.type) ||
                item.fieldName === column ||
                seen.has(item.fieldName)
            ) {
                continue;
            }
            seen.add(item.fieldName);
            options.push({name: item.fieldName, label: item.description || field.string});
        }
        return options;
    }

    get buttonLabel() {
        const option = this.options.find((opt) => opt.name === this.laneFieldName);
        return option ? option.label : _t("Swimlanes");
    }

    select(fieldName) {
        const column = this.columnGroupBy;
        this.env.searchModel.setSwimlaneGroupBys(fieldName ? [fieldName, column] : [column]);
    }
}

/**
 * Shown in the control panel of grouped kanban views (desktop only).
 */
export function showSwimlanePicker(env) {
    const searchModel = env.searchModel;
    return Boolean(
        env.config?.viewType === "kanban" &&
            !env.services.ui.isSmall &&
            searchModel &&
            searchModel.searchMenuTypes?.has("groupBy") &&
            searchModel.setSwimlaneGroupBys &&
            searchModel.groupBy.length
    );
}

const QUICK_CREATE_FIELD_TYPES = ["char", "boolean", "many2one", "selection", "many2many"];
const wrappedRenderers = new WeakMap();

/**
 * Wrap a kanban renderer: with a two-level group-by it draws swimlanes, each holding the
 * original renderer; otherwise it is the original renderer, untouched.
 */
export function swimlaneRenderer(Renderer) {
    if (Renderer.isSwimlaneRenderer) {
        return Renderer;
    }
    if (!wrappedRenderers.has(Renderer)) {
        class SwimlaneRenderer extends Component {
            static template = "deltatech_kanban_swimlanes.Renderer";
            static components = {KanbanSwimlanes};
            static isSwimlaneRenderer = true;

            props = useProps();

            setup() {
                this.Renderer = Renderer;
            }

            get isSwimlaneMode() {
                const list = this.props.list;
                return Boolean(list.isGrouped && (list.config.groupBy || []).length > 1);
            }

            get sumField() {
                return this.props.archInfo.progressAttributes?.sumField || false;
            }

            get laneProps() {
                const archInfo = this.props.archInfo;
                const {activeActions, onCreate} = archInfo;
                const lane = this.props.list.groups[0];
                const canQuickCreate = Boolean(
                    activeActions.quickCreate &&
                        (!onCreate || onCreate === "quick_create") &&
                        lane &&
                        QUICK_CREATE_FIELD_TYPES.includes(lane.list.groupByField?.type)
                );
                return {
                    ...this.props,
                    archInfo: {
                        ...archInfo,
                        activeActions: {...activeActions, createGroup: false},
                    },
                    canQuickCreate,
                    progressBarState: undefined,
                };
            }
        }
        wrappedRenderers.set(Renderer, SwimlaneRenderer);
    }
    return wrappedRenderers.get(Renderer);
}

function wrapKanbanView(view) {
    if (!view || view.type !== "kanban" || view.swimlanesWrapped || typeof view.props !== "function") {
        return;
    }
    const props = view.props;
    view.props = (...args) => {
        const result = props(...args);
        if (result.Renderer) {
            result.Renderer = swimlaneRenderer(result.Renderer);
        }
        return result;
    };
    view.swimlanesWrapped = true;
}

const viewRegistry = registry.category("views");
for (const view of viewRegistry.getAll()) {
    wrapKanbanView(view);
}
viewRegistry.addEventListener("UPDATE", ({detail}) => {
    if (detail.operation === "add") {
        wrapKanbanView(detail.value);
    }
});
