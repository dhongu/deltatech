/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {Domain} from "@web/core/domain";
import {RelationalModel} from "@web/model/relational_model/relational_model";
import {getFieldsSpec} from "@web/model/relational_model/utils";

/** Above this number of matches, a search does not open the branches by itself. */
export const LIST_TREE_AUTO_EXPAND_LIMIT = 500;

function orderByToString(orderBy) {
    return orderBy.map((o) => `${o.name} ${o.asc ? "ASC" : "DESC"}`).join(", ");
}

function m2oId(value) {
    if (!value) {
        return false;
    }
    if (Array.isArray(value)) {
        return value[0];
    }
    return typeof value === "object" ? value.id : value;
}

/**
 * The list model, able to load the records of a hierarchical model as a tree.
 *
 * Off, it is the standard model. On (see `listTree.enabled`), an ungrouped root list loads:
 * the top-level records (paged as usual), then, level by level, the children of the open
 * nodes, the number of children of every loaded record and the totals of the subtree of
 * every node that has children. The records are given to the list in the order of the tree.
 * Every call is a standard ORM call made as the user, so record rules and companies apply.
 */
export class ListTreeModel extends RelationalModel {
    setup(params, services) {
        super.setup(params, services);
        this.listTree = {
            // Set by the controller
            enabled: false,
            parentField: false,
            sumFields: [],
            hasFacets: () => false,
            // State of the tree
            expanded: new Set(),
            active: false,
            info: {},
            subtotals: {},
            muted: new Set(),
            searchKey: null,
            universe: null,
        };
    }

    isListTreeLoad(config) {
        const tree = this.listTree;
        return Boolean(
            tree.enabled &&
                tree.parentField &&
                config.isRoot &&
                !config.groupBy?.length &&
                !config.resIds &&
                !this.orm.isSample
        );
    }

    async _loadData(config, cache) {
        if (config.isRoot) {
            this.listTree.active = this.isListTreeLoad(config);
        }
        return super._loadData(config, cache);
    }

    async _loadUngroupedList(config, cache) {
        if (!this.isListTreeLoad(config)) {
            return super._loadUngroupedList(config, cache);
        }
        return this._loadListTree(config);
    }

    /**
     * Opens or closes a node. Closing also closes its open descendants.
     *
     * @param {Number} resId
     */
    toggleListTreeNode(resId) {
        const tree = this.listTree;
        if (tree.expanded.has(resId)) {
            const closing = [resId];
            while (closing.length) {
                const id = closing.pop();
                tree.expanded.delete(id);
                for (const [childId, info] of Object.entries(tree.info)) {
                    if (info.parentId === id && tree.expanded.has(Number(childId))) {
                        closing.push(Number(childId));
                    }
                }
            }
        } else {
            tree.expanded.add(resId);
        }
    }

    async _listTreeUniverse(config, parentField) {
        // The matches of the search and all their ancestors.
        const resModel = config.resModel;
        const context = config.context;
        const hasParentPath = "parent_path" in config.fields;
        const fieldNames = hasParentPath ? ["parent_path"] : [parentField];
        const matches = await this.orm.searchRead(resModel, config.domain, fieldNames, {context});
        const matchIds = new Set(matches.map((r) => r.id));
        const universe = new Set(matchIds);
        if (hasParentPath) {
            for (const rec of matches) {
                for (const part of (rec.parent_path || "").split("/")) {
                    const id = Number(part);
                    if (id) {
                        universe.add(id);
                    }
                }
            }
        } else {
            let pending = matches.map((r) => m2oId(r[parentField])).filter((id) => id && !universe.has(id));
            while (pending.length) {
                pending = [...new Set(pending)];
                pending.forEach((id) => universe.add(id));
                const parents = await this.orm.searchRead(resModel, [["id", "in", pending]], [parentField], {
                    context,
                });
                pending = parents.map((r) => m2oId(r[parentField])).filter((id) => id && !universe.has(id));
            }
        }
        const ancestors = [...universe].filter((id) => !matchIds.has(id));
        return {universe, matchIds, ancestors};
    }

    /**
     * The domain the tree works in: the list's domain, or the matches of the search and
     * their ancestors. Also resets the open nodes when the search changes.
     */
    async _listTreeBase(config) {
        const tree = this.listTree;
        const filtered = tree.hasFacets();
        const searchKey = JSON.stringify([filtered, config.domain]);
        const changed = searchKey !== tree.searchKey;
        tree.searchKey = searchKey;
        if (!filtered) {
            if (changed) {
                tree.universe = null;
                tree.muted = new Set();
            }
            return config.domain;
        }
        if (changed) {
            const {universe, matchIds, ancestors} = await this._listTreeUniverse(config, tree.parentField);
            tree.universe = universe;
            tree.muted = new Set(ancestors);
            tree.expanded = new Set(matchIds.size <= LIST_TREE_AUTO_EXPAND_LIMIT ? ancestors : []);
        }
        return [["id", "in", [...tree.universe]]];
    }

    _listTreeRootsDomain(base) {
        const P = this.listTree.parentField;
        let roots = [[P, "=", false]];
        if (this.listTree.universe) {
            roots = ["|", [P, "=", false], [P, "not in", [...this.listTree.universe]]];
        } else if (base.length) {
            roots = ["|", [P, "=", false], [P, "not any", base]];
        }
        return Domain.and([base, roots]).toList();
    }

    /**
     * Loads, level by level, the children of the open nodes among the given records.
     */
    async _listTreeChildren(config, base, records, kwargs) {
        const tree = this.listTree;
        const P = tree.parentField;
        const all = [...records];
        const seen = new Set(all.map((r) => r.id));
        let frontier = all.filter((r) => tree.expanded.has(r.id)).map((r) => r.id);
        while (frontier.length) {
            const domain = Domain.and([base, [[P, "in", frontier]]]).toList();
            const children = await this.orm.webSearchRead(config.resModel, domain, kwargs);
            const fresh = children.records.filter((r) => !seen.has(r.id));
            for (const rec of fresh) {
                seen.add(rec.id);
                all.push(rec);
            }
            frontier = fresh.filter((r) => tree.expanded.has(r.id)).map((r) => r.id);
        }
        return all;
    }

    /**
     * The number of children of every given record.
     */
    async _listTreeChildCount(config, base, ids) {
        const P = this.listTree.parentField;
        const childCount = {};
        if (!ids.length) {
            return childCount;
        }
        const domain = Domain.and([base, [[P, "in", ids]]]).toList();
        const groups = await this.orm.formattedReadGroup(config.resModel, domain, [P], ["__count"], {
            context: config.context,
        });
        for (const group of groups) {
            const id = m2oId(group[P]);
            if (id) {
                childCount[id] = group.__count;
            }
        }
        return childCount;
    }

    /**
     * The totals of the summed fields over the subtree of every given node.
     */
    async _listTreeSubtotals(config, base, nodeIds) {
        const sumFields = this.listTree.sumFields;
        const subtotals = {};
        if (!sumFields.length) {
            return subtotals;
        }
        const aggregates = sumFields.map((f) => `${f}:sum`);
        await Promise.all(
            nodeIds.map(async (id) => {
                const domain = Domain.and([base, [["id", "child_of", id]]]).toList();
                const [group] = await this.orm.formattedReadGroup(config.resModel, domain, [], aggregates, {
                    context: config.context,
                });
                subtotals[id] = Object.fromEntries(sumFields.map((f) => [f, group?.[`${f}:sum`] || 0]));
            })
        );
        return subtotals;
    }

    /**
     * Puts every record right after its parent (siblings keep the server order) and fills
     * the tree info used by the renderer.
     */
    _listTreeOrder(records, childCount, readParent) {
        const tree = this.listTree;
        const P = tree.parentField;
        const loaded = new Set(records.map((r) => r.id));
        const byParent = new Map();
        const parentOf = {};
        for (const rec of records) {
            const parentId = m2oId(rec[P]);
            parentOf[rec.id] = parentId;
            const key = parentId && loaded.has(parentId) ? parentId : 0;
            if (!byParent.has(key)) {
                byParent.set(key, []);
            }
            byParent.get(key).push(rec);
            if (readParent) {
                delete rec[P];
            }
        }
        const ordered = [];
        const info = {};
        const walk = (key, depth) => {
            for (const rec of byParent.get(key) || []) {
                info[rec.id] = {
                    depth,
                    parentId: parentOf[rec.id],
                    childCount: childCount[rec.id] || 0,
                    expanded: tree.expanded.has(rec.id),
                };
                ordered.push(rec);
                walk(rec.id, depth + 1);
            }
        };
        walk(0, 0);
        tree.info = info;
        return ordered;
    }

    async _loadListTree(config) {
        const P = this.listTree.parentField;
        const context = config.context;
        const base = await this._listTreeBase(config);

        const specification = getFieldsSpec(config.activeFields, config.fields, context);
        const readParent = !(P in specification);
        if (readParent) {
            specification[P] = {fields: {}};
        }
        const order = orderByToString(config.orderBy.filter((o) => o.name !== "__count"));
        const unlimited = config.countLimit === Number.MAX_SAFE_INTEGER;
        const roots = await this.orm.webSearchRead(config.resModel, this._listTreeRootsDomain(base), {
            specification,
            offset: config.offset,
            limit: config.limit,
            order,
            context,
            count_limit: unlimited ? undefined : config.countLimit + 1,
        });
        const records = await this._listTreeChildren(config, base, roots.records, {specification, order, context});
        const ids = records.map((r) => r.id);
        const childCount = await this._listTreeChildCount(config, base, ids);
        this.listTree.subtotals = await this._listTreeSubtotals(
            config,
            base,
            ids.filter((id) => childCount[id])
        );
        const ordered = this._listTreeOrder(records, childCount, readParent);
        return {records: ordered, length: roots.length};
    }
}
