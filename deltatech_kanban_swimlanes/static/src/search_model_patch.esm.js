import {SearchModel} from "@web/search/search_model";
import {patch} from "@web/core/utils/patch";

const GROUP_BY_TYPES = ["groupBy", "dateGroupBy"];

patch(SearchModel.prototype, {
    /**
     * Replace the active group-bys with the given ones, in this order, in a single update.
     * Going back to the view's own default group-by restores it as a default (no facet).
     *
     * @param {string[]} groupBys e.g. ["user_id", "stage_id"]
     */
    setSwimlaneGroupBys(groupBys) {
        if (!("swimlaneDefaultGroupBy" in this)) {
            this.swimlaneDefaultGroupBy = this.defaultGroupBy ? [...this.defaultGroupBy] : null;
        }
        // The query is a proxy in 20: filter it in place, never replace it
        this._filterQuery((queryElem) => !GROUP_BY_TYPES.includes(this.searchItems[queryElem.searchItemId]?.type));
        const original = this.swimlaneDefaultGroupBy;
        if (original && JSON.stringify(original) === JSON.stringify(groupBys)) {
            this.defaultGroupBy = [...original];
            this._checkOrderByCountStatus();
            this._notify();
            return;
        }
        // The default group-by is a signal in 20, behind a getter/setter
        this.defaultGroupBy = undefined;
        for (const groupBy of groupBys) {
            this.query.push(this._swimlaneQueryElem(groupBy));
        }
        this._checkOrderByCountStatus();
        this._notify();
    },

    _swimlaneQueryElem(groupBy) {
        const [fieldName, intervalId] = groupBy.split(":");
        const field = this.searchViewFields[fieldName] || {};
        const type = ["date", "datetime"].includes(field.type) ? "dateGroupBy" : "groupBy";
        let item = Object.values(this.searchItems).find(
            (searchItem) => searchItem.type === type && searchItem.fieldName === fieldName
        );
        if (!item) {
            const firstGroupBy = Object.values(this.searchItems).find((searchItem) =>
                GROUP_BY_TYPES.includes(searchItem.type)
            );
            item = {
                type,
                description: field.string || fieldName,
                fieldName,
                fieldType: field.type,
                groupId: firstGroupBy ? firstGroupBy.groupId : this.nextGroupId++,
                groupNumber: this.nextGroupNumber++,
                id: this.nextId++,
                custom: true,
            };
            if (type === "dateGroupBy") {
                item.defaultIntervalId = intervalId || "month";
            }
            this.searchItems[item.id] = item;
        }
        return type === "dateGroupBy"
            ? {searchItemId: item.id, intervalId: intervalId || item.defaultIntervalId}
            : {searchItemId: item.id};
    },
});
